"""Локальная эмуляция счетов и финансовых операций в SQLite."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, timedelta
from hashlib import sha1
from statistics import median
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import BankAccount, CalendarEvent, Counterparty, DataSource, LedgerTransaction, SyncState
from app.domain.categorization import categorize_purpose, is_likely_recurring


def _as_of(db: Session | None = None, organization_id: str | None = None) -> date:
    if db is not None and organization_id:
        state = db.get(SyncState, organization_id)
        if state and state.simulation_date:
            return date.fromisoformat(state.simulation_date)
    return date.fromisoformat(settings.as_of_date)


def _txn_amount(raw) -> int:
    if isinstance(raw, dict):
        return abs(int(raw.get("value") or 0))
    return abs(int(raw or 0))


def upsert_accounts_from_mock(db: Session, organization_id: str, accounts: list[dict]) -> list[BankAccount]:
    saved: list[BankAccount] = []
    for idx, account in enumerate(accounts):
        if account.get("currency") not in (None, "RUB"):
            continue
        if account.get("status") not in (None, "ACTIVE"):
            continue
        account_id = account.get("accountId") or f"acc-local-{idx}"
        balance = account.get("balance") or {}
        available = int(balance.get("available") or balance.get("current") or 0)
        current = int(balance.get("current") or available)
        row = db.get(BankAccount, account_id)
        # CLOSED — служебный статус демо-сброса, мок не должен его «оживлять»
        if row is not None and row.status == "CLOSED":
            continue
        if row is None:
            row = BankAccount(
                id=account_id,
                organization_id=organization_id,
                balance_available=available,
                balance_current=current,
                is_primary=idx == 0,
            )
            db.add(row)
        else:
            row.organization_id = organization_id
            row.balance_available = available
            row.balance_current = current
        row.account_number = account.get("accountNumber") or row.account_number or ""
        row.name = account.get("name") or row.name or (
            "Основной расчётный счёт" if idx == 0 else f"Счёт {idx + 1}"
        )
        row.currency = account.get("currency") or row.currency or "RUB"
        if row.status != "CLOSED":
            row.status = account.get("status") or row.status or "ACTIVE"
        row.bank_name = row.bank_name or "АО «АЛЬФА-БАНК»"
        if idx == 0 and not any(a.is_primary for a in saved):
            row.is_primary = True
        saved.append(row)

    active_ids = {row.id for row in saved}
    other_accounts = list(
        db.scalars(
            select(BankAccount).where(BankAccount.organization_id == organization_id)
        )
    )
    for row in other_accounts:
        if row.id not in active_ids:
            row.status = "CLOSED"
            row.is_primary = False
            row.balance_available = 0
            row.balance_current = 0
    return saved


def apply_local_product_credits(db: Session, organization_id: str) -> int:
    """После sync из мока вернуть на баланс локальные выдачи BANK_PRODUCT.

    Мок Customer Data не знает про выдачу овердрафта в нашем ledger: без этого
    шага POST /dashboard/sync затирает зачисление и снова открывает разрыв.
    """
    txns = list(
        db.scalars(
            select(LedgerTransaction)
            .where(LedgerTransaction.organization_id == organization_id)
            .where(LedgerTransaction.source == "BANK_PRODUCT")
            .where(LedgerTransaction.direction == "CREDIT")
            .where(LedgerTransaction.category == "LOAN_DISBURSEMENT")
        )
    )
    if not txns:
        return 0

    by_account: dict[str, int] = {}
    orphan_amount = 0
    for txn in txns:
        amount = int(txn.amount or 0)
        if amount <= 0:
            continue
        if txn.account_id:
            by_account[txn.account_id] = by_account.get(txn.account_id, 0) + amount
        else:
            orphan_amount += amount

    applied = 0
    primary = db.scalar(
        select(BankAccount)
        .where(BankAccount.organization_id == organization_id)
        .where(BankAccount.is_primary.is_(True))
        .where(BankAccount.status == "ACTIVE")
        .limit(1)
    )

    for account_id, amount in by_account.items():
        account = db.get(BankAccount, account_id)
        if account is None or account.status == "CLOSED" or account.organization_id != organization_id:
            account = primary
        if account is None:
            continue
        account.balance_available = int(account.balance_available or 0) + amount
        account.balance_current = int(account.balance_current or 0) + amount
        applied += amount

    if orphan_amount and primary is not None:
        primary.balance_available = int(primary.balance_available or 0) + orphan_amount
        primary.balance_current = int(primary.balance_current or 0) + orphan_amount
        applied += orphan_amount

    return applied


def upsert_transactions_from_mock(
    db: Session,
    organization_id: str,
    transactions: list[dict],
) -> int:
    count = 0
    for txn in transactions:
        txn_id = txn.get("transactionId") or txn.get("id") or f"txn-{uuid4().hex[:10]}"
        booking = txn.get("bookingDate") or txn.get("documentDate")
        if not booking:
            continue
        direction = (txn.get("direction") or "").upper()
        if direction not in {"CREDIT", "DEBIT"}:
            # эвристика по знаку
            amount_raw = txn.get("amount")
            value = _txn_amount(amount_raw)
            if isinstance(amount_raw, (int, float)) and amount_raw < 0:
                direction = "DEBIT"
            else:
                direction = direction or "CREDIT"
        else:
            value = _txn_amount(txn.get("amount"))

        row = db.get(LedgerTransaction, txn_id)
        if row is None:
            row = LedgerTransaction(id=txn_id, organization_id=organization_id, account_id="")
            db.add(row)
            count += 1
        row.organization_id = organization_id
        row.account_id = txn.get("accountId") or row.account_id or "acc-unknown"
        row.booking_date = str(booking)[:10]
        row.direction = direction
        row.amount = value
        amount_raw = txn.get("amount")
        row.currency = (
            amount_raw.get("currency") if isinstance(amount_raw, dict) else None
        ) or txn.get("currency") or "RUB"
        row.title = (
            txn.get("paymentPurpose")
            or txn.get("purpose")
            or txn.get("description")
            or txn.get("title")
            or "Операция по счёту"
        )
        cp = txn.get("counterparty") or {}
        if isinstance(cp, dict):
            row.counterparty_name = cp.get("name") or cp.get("fullName")
        else:
            row.counterparty_name = txn.get("counterpartyName")
        row.category = txn.get("category") or (
            "REVENUE" if direction == "CREDIT" else categorize_purpose(row.title)
        )
        row.source = "BANK_STATEMENT"
    return count


def upsert_counterparties_from_transactions(
    db: Session,
    organization_id: str,
    transactions: list[dict],
) -> int:
    saved = 0
    loaded: dict[str, Counterparty] = {}
    for txn in transactions:
        cp = txn.get("counterparty") or {}
        if not isinstance(cp, dict):
            continue
        name = (cp.get("name") or cp.get("fullName") or "").strip()
        inn = (cp.get("inn") or "").strip()
        account_number = (cp.get("accountNumber") or "").strip()
        if not name:
            continue
        identity = inn or account_number or name.casefold()
        row_id = f"cp-bank-{sha1(identity.encode('utf-8')).hexdigest()[:12]}"
        row = loaded.get(row_id) or db.get(Counterparty, row_id)
        if row is None:
            row = Counterparty(id=row_id, organization_id=organization_id, name=name)
            db.add(row)
            saved += 1
        loaded[row_id] = row
        row.organization_id = organization_id
        row.name = name
        row.inn = inn
        row.role = "Покупатель" if (txn.get("direction") or "").upper() == "CREDIT" else "Поставщик"
        row.note = f"Счет {account_number}" if account_number else "Из банковской выписки"
    return saved


def rebuild_recurring_calendar_events(
    db: Session,
    organization_id: str,
    *,
    as_of: date | None = None,
    months_ahead: int = 3,
) -> int:
    """Строит будущие обязательные платежи из устойчивых шаблонов выписки."""
    anchor = as_of or _as_of()
    rows = list(
        db.scalars(
            select(LedgerTransaction)
            .where(LedgerTransaction.organization_id == organization_id)
            .where(LedgerTransaction.direction == "DEBIT")
            .where(LedgerTransaction.booking_date <= anchor.isoformat())
        )
    )
    groups: dict[tuple[str, int], list[LedgerTransaction]] = {}
    for row in rows:
        if not is_likely_recurring(row.title, row.category):
            continue
        booking = date.fromisoformat(row.booking_date)
        groups.setdefault((row.category, booking.day), []).append(row)

    titles = {
        "SALARY": "Выплата заработной платы",
        "TAX": "ЕНП (налоги и взносы)",
        "RENT": "Аренда производственного помещения",
        "UTILITIES": "Коммунальные платежи",
    }
    created = 0
    expected_ids: set[str] = set()
    for (category, day), samples in groups.items():
        sample_months = {row.booking_date[:7] for row in samples}
        if len(sample_months) < 3 or category not in titles:
            continue
        amount = int(median(row.amount for row in samples))
        for offset in range(months_ahead + 1):
            month_index = anchor.month - 1 + offset
            year = anchor.year + month_index // 12
            month = month_index % 12 + 1
            event_date = date(year, month, min(day, monthrange(year, month)[1]))
            if event_date <= anchor:
                continue
            event_id = f"pattern-{category.lower()}-{event_date.isoformat()}"
            expected_ids.add(event_id)
            event = db.get(CalendarEvent, event_id)
            if event is None:
                event = CalendarEvent(id=event_id)
                db.add(event)
                created += 1
                event.match_status = "POTENTIAL"
                event.matched_amount = 0
            event.organization_id = organization_id
            event.date = event_date.isoformat()
            event.type = "EXPENSE"
            event.title = titles[category]
            event.amount = amount
            event.currency = "RUB"
            event.category = category
            event.source = "TRANSACTION_PATTERN"
            event.financial_layer = "POTENTIAL_EXPENSE"
            event.requirement = "MANDATORY"
            event.flexibility = "FIXED"
            event.recurrence_template_id = f"template-{category.lower()}-{day}"

    existing_patterns = list(
        db.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.organization_id == organization_id)
            .where(CalendarEvent.source == "TRANSACTION_PATTERN")
        )
    )
    for event in existing_patterns:
        if event.id not in expected_ids:
            db.delete(event)
    return created


def seed_synthetic_ledger(db: Session, organization_id: str) -> None:
    """Если мок не отдал операции — кладём синтетическую выписку на 6 месяцев."""
    existing = db.scalar(
        select(LedgerTransaction.id)
        .where(LedgerTransaction.organization_id == organization_id)
        .limit(1)
    )
    if existing:
        return

    primary = db.scalar(
        select(BankAccount)
        .where(BankAccount.organization_id == organization_id)
        .where(BankAccount.is_primary.is_(True))
        .limit(1)
    )
    if primary is None:
        from app.services.seed import DEMO_PRIMARY_ACCOUNT_ID, DEMO_PRIMARY_ACCOUNT_NUMBER

        primary = BankAccount(
            id=DEMO_PRIMARY_ACCOUNT_ID,
            organization_id=organization_id,
            account_number=DEMO_PRIMARY_ACCOUNT_NUMBER,
            name="Основной расчётный счёт",
            balance_available=2_830_000,
            balance_current=2_830_000,
            is_primary=True,
        )
        db.add(primary)

    as_of = _as_of(db, organization_id)
    patterns = [
        ("CREDIT", 3_200_000, "Выручка эквайринг + контрагенты", "ООО Вектор-Снаб", "ACQUIRING"),
        ("DEBIT", 1_800_000, "Закупка сырья и комплектующих", "ООО Продукт-Сибирь", "SUPPLIER"),
        ("DEBIT", 420_000, "Фонд оплаты труда", None, "SALARY"),
        ("DEBIT", 280_000, "ЕНП / налоги", None, "TAX"),
        ("CREDIT", 750_000, "Оплата по накладной", "ООО Вектор-Снаб", "OTHER"),
        ("DEBIT", 95_000, "Аренда цеха", "ООО Индустриальный парк", "RENT"),
    ]
    for month_offset in range(5, -1, -1):
        year = as_of.year
        month = as_of.month - month_offset
        while month <= 0:
            month += 12
            year -= 1
        # середина месяца
        day = min(15, 28)
        booking = date(year, month, day).isoformat()
        scale = 1.0 + (5 - month_offset) * 0.03
        for idx, (direction, base_amount, title, cp, category) in enumerate(patterns):
            amount = int(base_amount * scale)
            # в «текущем» месяце чуть больше расходов для драмы графика
            if month_offset == 0 and direction == "DEBIT":
                amount = int(amount * 1.05)
            db.add(
                LedgerTransaction(
                    id=f"synth-{year}{month:02d}-{idx}",
                    organization_id=organization_id,
                    account_id=primary.id,
                    booking_date=booking,
                    direction=direction,
                    amount=amount,
                    title=title,
                    counterparty_name=cp,
                    category=category,
                    source="SYNTHETIC_SEED",
                )
            )


def seed_counterparties(db: Session, organization_id: str) -> None:
    existing = db.scalar(
        select(Counterparty.id)
        .where(Counterparty.organization_id == organization_id)
        .limit(1)
    )
    if existing:
        return
    defaults = [
        ("cp-1", "ООО «Вектор-Снаб»", "5401987654", "Дебитор", "Накладная № 104"),
        ("cp-2", "ООО «СеверСталь»", "7701234567", "Поставщик", "Металлопрокат"),
        ("cp-3", "ООО «Продукт-Сибирь»", "5402112233", "Поставщик", "Сырьё и комплектующие"),
        ("cp-4", "ООО «ДомПроект»", "5403445566", "Покупатель", "Договор №128"),
    ]
    for cid, name, inn, role, note in defaults:
        db.add(
            Counterparty(
                id=cid,
                organization_id=organization_id,
                name=name,
                inn=inn,
                role=role,
                note=note,
            )
        )


def seed_data_sources(db: Session, organization_id: str, accounts_count: int = 2) -> None:
    specs = [
        ("bank", "Выписки Альфа-Банка", "Расчётный и налоговый счета", "connected", f"{max(accounts_count, 1)} счёта"),
        ("1c", "1С:Предприятие 8.3", "Плановые начисления и зарплата", "connected", "Подключено"),
        ("edo", "ЭДО Диадок / СБИС", "Входящие/исходящие УПД", "connected", "14 счетов"),
    ]
    for code, name, meta, status, detail in specs:
        source_id = f"{organization_id}-{code}"
        row = db.get(DataSource, source_id)
        if row is None:
            row = DataSource(id=source_id, organization_id=organization_id, code=code)
            db.add(row)
        row.name = name
        row.meta = meta
        if not row.status:
            row.status = status
        row.detail = detail if row.status == "connected" else "Отключено"


def list_accounts_as_mock(db: Session, organization_id: str) -> list[dict]:
    rows = list(
        db.scalars(
            select(BankAccount)
            .where(BankAccount.organization_id == organization_id)
            .order_by(BankAccount.is_primary.desc(), BankAccount.id.asc())
        )
    )
    return [
        {
            "accountId": r.id,
            "accountNumber": r.account_number,
            "name": r.name,
            "currency": r.currency,
            "status": r.status,
            "isPrimary": bool(r.is_primary),
            "balance": {"available": r.balance_available, "current": r.balance_current},
        }
        for r in rows
    ]


def list_transactions_as_mock(db: Session, organization_id: str) -> list[dict]:
    rows = list(
        db.scalars(
            select(LedgerTransaction)
            .where(LedgerTransaction.organization_id == organization_id)
            .order_by(LedgerTransaction.booking_date.desc(), LedgerTransaction.id.asc())
        )
    )
    return [
        {
            "transactionId": r.id,
            "accountId": r.account_id,
            "bookingDate": r.booking_date,
            "documentDate": r.booking_date,
            "direction": r.direction,
            "amount": {"value": r.amount, "currency": r.currency},
            "purpose": r.title,
            "title": r.title,
            "counterpartyName": r.counterparty_name,
            "counterparty": {"name": r.counterparty_name} if r.counterparty_name else None,
            "category": r.category,
            "source": r.source,
        }
        for r in rows
    ]


def list_counterparties(db: Session, organization_id: str) -> list[dict]:
    rows = list(
        db.scalars(
            select(Counterparty)
            .where(Counterparty.organization_id == organization_id)
            .order_by(Counterparty.created_at.desc())
        )
    )
    return [
        {
            "id": r.id,
            "name": r.name,
            "inn": r.inn,
            "role": r.role,
            "note": r.note,
            "createdAt": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


def create_counterparty(db: Session, organization_id: str, payload: dict) -> dict:
    row = Counterparty(
        id=f"cp-{uuid4().hex[:8]}",
        organization_id=organization_id,
        name=(payload.get("name") or "").strip(),
        inn=(payload.get("inn") or "").strip(),
        role=payload.get("role") or "Поставщик",
        note=(payload.get("note") or "").strip(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "name": row.name,
        "inn": row.inn,
        "role": row.role,
        "note": row.note,
    }


def delete_counterparty(db: Session, organization_id: str, counterparty_id: str) -> bool:
    row = db.get(Counterparty, counterparty_id)
    if row is None or row.organization_id != organization_id:
        return False
    db.delete(row)
    db.commit()
    return True


def list_data_sources(db: Session, organization_id: str) -> list[dict]:
    seed_data_sources(db, organization_id)
    db.commit()
    rows = list(
        db.scalars(
            select(DataSource)
            .where(DataSource.organization_id == organization_id)
            .order_by(DataSource.code.asc())
        )
    )
    return [
        {
            "id": r.id,
            "code": r.code,
            "name": r.name,
            "meta": r.meta,
            "status": r.status,
            "detail": r.detail,
        }
        for r in rows
    ]


def toggle_data_source(db: Session, organization_id: str, source_id: str) -> dict | None:
    row = db.get(DataSource, source_id)
    if row is None or row.organization_id != organization_id:
        return None
    row.status = "disconnected" if row.status == "connected" else "connected"
    row.detail = "Подключено" if row.status == "connected" else "Отключено"
    row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "code": row.code,
        "name": row.name,
        "meta": row.meta,
        "status": row.status,
        "detail": row.detail,
    }


def add_manual_transaction(db: Session, organization_id: str, payload: dict) -> dict:
    """Ручная операция в эмуляторе выписки (для демо)."""
    primary = db.scalar(
        select(BankAccount)
        .where(BankAccount.organization_id == organization_id)
        .where(BankAccount.is_primary.is_(True))
        .limit(1)
    )
    account_id = (primary.id if primary else None) or payload.get("accountId") or "acc-demo"
    direction = (payload.get("direction") or payload.get("type") or "DEBIT").upper()
    if direction in {"EXPENSE", "OUT"}:
        direction = "DEBIT"
    if direction in {"INCOME", "IN"}:
        direction = "CREDIT"
    amount = abs(int(payload.get("amount") or 0))
    booking = payload.get("date") or _as_of(db, organization_id).isoformat()
    row = LedgerTransaction(
        id=f"manual-{uuid4().hex[:10]}",
        organization_id=organization_id,
        account_id=account_id,
        booking_date=str(booking)[:10],
        direction=direction,
        amount=amount,
        title=(payload.get("title") or payload.get("name") or "Ручная операция").strip(),
        counterparty_name=payload.get("counterpartyName"),
        category=payload.get("category") or "OTHER",
        source="USER",
    )
    db.add(row)
    if primary:
        delta = amount if direction == "CREDIT" else -amount
        primary.balance_available += delta
        primary.balance_current += delta
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "bookingDate": row.booking_date,
        "direction": row.direction,
        "amount": row.amount,
        "title": row.title,
    }
