from __future__ import annotations

from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import verify_service_token
from app.state import store

router = APIRouter(
    prefix="/internal/customer-data/v1",
    tags=["1. Customer Data Mock"],
    dependencies=[Depends(verify_service_token)],
)

ACCOUNT_ID = "acc-4821"
ACCOUNT_NUMBER = "40702810900000004821"


def _transaction(
    transaction_id: str,
    booking_date: str,
    direction: str,
    amount: int,
    counterparty_name: str,
    counterparty_inn: str,
    counterparty_account: str,
    purpose: str,
) -> dict[str, Any]:
    return {
        "transactionId": transaction_id,
        "accountId": ACCOUNT_ID,
        "bookingDate": booking_date,
        "documentDate": booking_date,
        "direction": direction,
        "amount": {"value": amount, "currency": "RUB"},
        "counterparty": {
            "name": counterparty_name,
            "inn": counterparty_inn,
            "accountNumber": counterparty_account,
        },
        "paymentPurpose": purpose,
    }


def _build_transactions() -> list[dict[str, Any]]:
    transactions: list[dict[str, Any]] = []
    months = [
        ("03", 1_080_000, 1_160_000),
        ("04", 1_140_000, 1_220_000),
        ("05", 1_190_000, 1_280_000),
        ("06", 1_210_000, 1_310_000),
        ("07", 1_260_000, 1_350_000),
        ("08", 1_280_000, 1_390_000),
        ("09", 1_320_000, 1_440_000),
        ("10", 1_360_000, 1_520_000),
    ]
    for month, primary_revenue, secondary_revenue in months:
        prefix = f"2026-{month}"
        transactions.extend([
            _transaction(f"txn-{month}-01", f"{prefix}-03", "CREDIT", primary_revenue, "ООО ДомПроект", "5408123456", "40702810800000000009", f"Оплата по договору №128 за {month}.2026, в том числе НДС"),
            _transaction(f"txn-{month}-02", f"{prefix}-05", "DEBIT", 40_000, "АО Альфа-Банк", "7728168971", "47422810000000000077", "Погашение кредита по договору №ALFA-77"),
            _transaction(f"txn-{month}-03", f"{prefix}-08", "DEBIT", 310_000, "ООО МеталлКомплект", "5407654322", "40702810400000000002", f"Оплата металлопроката по договору №41 за {month}.2026"),
            _transaction(f"txn-{month}-04", f"{prefix}-12", "CREDIT", secondary_revenue, "ООО Вектор-Снаб", "5408456789", "40702810800000000019", f"Оплата продукции по договору поставки №VS-24 за {month}.2026"),
            _transaction(f"txn-{month}-05", f"{prefix}-15", "DEBIT", 420_000, "Сотрудники ООО Вектор", "5406999001", "40817810000000000001", f"Заработная плата за первую половину {month}.2026 по реестру"),
            _transaction(f"txn-{month}-06", f"{prefix}-20", "DEBIT", 280_000, "УФК по Новосибирской области", "5406100001", "40101810900000010001", f"ЕНП: НДС, НДФЛ и страховые взносы за {month}.2026"),
            _transaction(f"txn-{month}-07", f"{prefix}-25", "DEBIT", 165_000, "ООО СибПромАренда", "5408333444", "40702810900000000015", f"Аренда производственного помещения за {month}.2026"),
            _transaction(f"txn-{month}-08", f"{prefix}-28", "DEBIT", 420_000, "Сотрудники ООО Вектор", "5406999001", "40817810000000000001", f"Окончательный расчет заработной платы за {month}.2026 по реестру"),
        ])
    transactions.extend([
        _transaction("txn-06-90", "2026-06-17", "DEBIT", 585_000, "ООО СтанкоСервис", "5406777888", "40702810200000000055", "Ремонт токарного станка по счету №614"),
        _transaction("txn-08-90", "2026-08-19", "CREDIT", 490_000, "АО Сибирские Машины", "5408000111", "40702810100000000061", "Аванс 30% по спецификации №7 к договору №203"),
        _transaction("txn-10-90", "2026-10-15", "DEBIT", 380_000, "ООО Продукт-Сибирь", "5407654321", "40702810400000000002", "Оплата поставки комплектующих по договору №41"),
    ])
    return sorted(transactions, key=lambda item: (item["bookingDate"], item["transactionId"]), reverse=True)


TRANSACTIONS = _build_transactions()


@router.get("/organizations/{organization_id}")
def get_organization(organization_id: str) -> dict[str, Any]:
    result = {
        "organizationId": organization_id,
        "legalForm": "LEGAL_ENTITY",
        "fullName": "ООО Вектор",
        "shortName": "Вектор",
        "inn": "5401234567",
        "kpp": "540101001",
        "ogrn": "1235400000001",
        "registrationDate": "2021-04-12",
        "industry": {"okved": "25.62", "name": "Механическая обработка металлических изделий"},
        "status": "ACTIVE",
    }
    store.log("Customer Data", "GET", f"/organizations/{organization_id}", 200, "Профиль организации")
    return result


@router.get("/organizations/{organization_id}/accounts")
def get_accounts(organization_id: str) -> dict[str, Any]:
    result = {"accounts": [{
        "accountId": ACCOUNT_ID,
        "accountNumber": ACCOUNT_NUMBER,
        "currency": "RUB",
        "status": "ACTIVE",
        "balance": {"current": 1_180_000, "available": 1_080_000, "holds": 100_000, "overdraftLimit": 0, "asOf": "2026-10-23T09:00:00+07:00"},
    }]}
    store.log("Customer Data", "GET", f"/organizations/{organization_id}/accounts", 200, "1 активный счет")
    return result


@router.get("/accounts/{account_id}/transactions")
def get_transactions(
    account_id: str,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
    cursor: Annotated[int | None, Query(ge=0)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> dict[str, Any]:
    if account_id != ACCOUNT_ID:
        raise HTTPException(status_code=404, detail="Счет не найден")
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="Параметр from не может быть позже to")
    filtered = [
        transaction for transaction in TRANSACTIONS
        if (date_from is None or date.fromisoformat(transaction["bookingDate"]) >= date_from)
        and (date_to is None or date.fromisoformat(transaction["bookingDate"]) <= date_to)
    ]
    offset = cursor or 0
    page = filtered[offset:offset + limit]
    next_cursor = offset + limit if offset + limit < len(filtered) else None
    store.log("Customer Data", "GET", f"/accounts/{account_id}/transactions", 200, f"{len(page)} из {len(filtered)} операций")
    return {
        "transactions": page,
        "period": {"from": date_from.isoformat() if date_from else None, "to": date_to.isoformat() if date_to else None},
        "page": {"limit": limit, "returned": len(page), "total": len(filtered)},
        "nextCursor": str(next_cursor) if next_cursor is not None else None,
    }


@router.get("/organizations/{organization_id}/credit-obligations")
def get_credit_obligations(organization_id: str) -> dict[str, Any]:
    schedule = [
        {"paymentDate": f"2026-{month:02d}-05", "principal": 32_000, "interest": 8_000, "amount": 40_000, "status": "PLANNED"}
        for month in (11, 12)
    ] + [
        {"paymentDate": f"2027-{month:02d}-05", "principal": 32_000, "interest": 8_000, "amount": 40_000, "status": "PLANNED"}
        for month in range(1, 7)
    ]
    result = {"obligations": [{
        "obligationId": "alfa-loan-77",
        "lender": {"name": "АО Альфа-Банк", "inn": "7728168971"},
        "contractNumber": "ALFA-77",
        "type": "WORKING_CAPITAL_LOAN",
        "originalAmount": 1_200_000,
        "outstandingAmount": 630_000,
        "monthlyPayment": 40_000,
        "nextPaymentDate": "2026-11-05",
        "nextPayment": schedule[0],
        "schedule": schedule,
        "status": "ACTIVE",
    }]}
    store.log("Customer Data", "GET", f"/organizations/{organization_id}/credit-obligations", 200, "1 обязательство, 8 платежей")
    return result
