"""Выгрузка реестра платежей из SQLite в Excel (.xlsx)."""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import BankAccount, CalendarEvent, LedgerTransaction
from app.deps import BankContext
from app.domain.payment_status import derive_payment_status, payment_status_label
from app.services.dashboard_service import _as_of


def _type_label(raw: str) -> str:
    value = (raw or "").upper()
    if value in {"INCOME", "CREDIT"}:
        return "Поступление"
    return "Расход"


def build_payment_register_xlsx(db: Session, ctx: BankContext) -> bytes:
    as_of = _as_of(db, ctx.organization_id)
    events = list(
        db.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.organization_id == ctx.organization_id)
            .order_by(CalendarEvent.date.asc(), CalendarEvent.id.asc())
        )
    )
    accounts = {
        row.id: row
        for row in db.scalars(
            select(BankAccount).where(BankAccount.organization_id == ctx.organization_id)
        )
    }
    transactions = list(
        db.scalars(
            select(LedgerTransaction)
            .where(LedgerTransaction.organization_id == ctx.organization_id)
            .order_by(LedgerTransaction.booking_date.asc(), LedgerTransaction.id.asc())
        )
    )

    rows: list[dict] = []
    for event in events:
        status = derive_payment_status(
            match_status=event.match_status,
            event_date=event.date,
            as_of=as_of,
            kind="potential",
        )
        rows.append(
            {
                "date": event.date,
                "type": _type_label(event.type),
                "title": event.title,
                "counterparty": event.counterparty_name or "",
                "layer": "План",
                "amount": int(event.amount or 0) * (1 if event.type == "INCOME" else -1),
                "status": payment_status_label(status),
                "statusCode": status,
                "category": event.category or "",
                "source": event.source or "",
                "account": "",
                "match": event.match_status or "",
                "id": event.id,
            }
        )

    for txn in transactions:
        account = accounts.get(txn.account_id)
        signed = int(txn.amount or 0) if txn.direction == "CREDIT" else -int(txn.amount or 0)
        rows.append(
            {
                "date": txn.booking_date,
                "type": _type_label(txn.direction),
                "title": txn.title or "Банковская операция",
                "counterparty": txn.counterparty_name or "",
                "layer": "Факт",
                "amount": signed,
                "status": payment_status_label("EXECUTED"),
                "statusCode": "EXECUTED",
                "category": txn.category or "",
                "source": txn.source or "BANK",
                "account": (account.account_number if account else "") or "",
                "match": "FACT",
                "id": txn.id,
            }
        )

    rows.sort(key=lambda item: (item["date"] or "", 0 if item["layer"] == "План" else 1, item["id"]))

    wb = Workbook()
    ws = wb.active
    ws.title = "Реестр платежей"

    header_font = Font(name="Arial", bold=True, color="FFFFFF", size=11)
    cell_font = Font(name="Arial", size=10)
    header_fill = PatternFill("solid", fgColor="EF3124")
    overdue_fill = PatternFill("solid", fgColor="FDE8E8")
    executed_fill = PatternFill("solid", fgColor="E8F8EF")
    thin = Border(
        left=Side(style="thin", color="D0D0D0"),
        right=Side(style="thin", color="D0D0D0"),
        top=Side(style="thin", color="D0D0D0"),
        bottom=Side(style="thin", color="D0D0D0"),
    )

    headers = [
        "Дата",
        "Тип",
        "Назначение",
        "Контрагент",
        "Слой",
        "Сумма, ₽",
        "Статус",
        "Категория",
        "Источник",
        "Счёт",
        "Сверка (БД)",
        "ID",
    ]
    ws.append(headers)
    for col, _ in enumerate(headers, start=1):
        cell = ws.cell(1, col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin

    for row in rows:
        ws.append(
            [
                row["date"],
                row["type"],
                row["title"],
                row["counterparty"],
                row["layer"],
                row["amount"],
                row["status"],
                row["category"],
                row["source"],
                row["account"],
                row["match"],
                row["id"],
            ]
        )
        r_idx = ws.max_row
        fill = None
        if row["statusCode"] == "OVERDUE":
            fill = overdue_fill
        elif row["statusCode"] == "EXECUTED":
            fill = executed_fill
        for col in range(1, len(headers) + 1):
            cell = ws.cell(r_idx, col)
            cell.font = cell_font
            cell.border = thin
            if fill is not None:
                cell.fill = fill
            if col == 6:
                cell.number_format = '#,##0'
                cell.alignment = Alignment(horizontal="right")

    widths = [12, 14, 42, 28, 10, 14, 18, 14, 18, 22, 14, 28]
    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{ws.max_row}"
    ws.freeze_panes = "A2"

    meta = wb.create_sheet("Параметры выгрузки", 1)
    meta["A1"] = "Параметр"
    meta["B1"] = "Значение"
    meta["A1"].font = header_font
    meta["B1"].font = header_font
    meta["A1"].fill = header_fill
    meta["B1"].fill = header_fill
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    meta_rows = [
        ("Организация", ctx.organization_id),
        ("Локальная дата кабинета (as_of)", as_of.isoformat()),
        ("Сформировано", generated),
        ("Строк в реестре", len(rows)),
        ("Плановых событий (calendar_events)", len(events)),
        ("Фактов выписки (ledger_transactions)", len(transactions)),
        ("Источник данных", "SQLite ledger FinForge"),
        (
            "Примечание",
            "Статус плана считается относительно локальной даты: дата < as_of и нет сверки → Просрочен.",
        ),
    ]
    for key, value in meta_rows:
        meta.append([key, value])
        meta.cell(meta.max_row, 1).font = cell_font
        meta.cell(meta.max_row, 2).font = cell_font
    meta.column_dimensions["A"].width = 42
    meta.column_dimensions["B"].width = 56

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
