from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.dependencies import verify_service_token
from app.state import store


router = APIRouter(
    prefix="/internal/customer-data/v1",
    tags=["1. Customer Data Mock"],
    dependencies=[Depends(verify_service_token)],
)


@router.get("/organizations/{organization_id}")
async def get_organization(organization_id: str) -> dict:
    result = {
        "organizationId": organization_id,
        "legalForm": "LEGAL_ENTITY",
        "fullName": "ООО Северная чашка",
        "shortName": "Северная чашка",
        "inn": "5401234567",
        "kpp": "540101001",
        "ogrn": "1235400000001",
        "registrationDate": "2021-04-12",
        "industry": {"okved": "56.10", "name": "Деятельность ресторанов и кафе"},
        "status": "ACTIVE",
    }
    store.log("Customer Data", "GET", f"/organizations/{organization_id}", 200, "Профиль организации")
    return result


@router.get("/organizations/{organization_id}/accounts")
async def get_accounts(organization_id: str) -> dict:
    result = {"accounts": [{
        "accountId": "acc-001",
        "accountNumber": "40702810900000000001",
        "currency": "RUB",
        "status": "ACTIVE",
        "balance": {"current": 1_180_000, "available": 1_080_000, "holds": 100_000, "overdraftLimit": 0},
    }]}
    store.log("Customer Data", "GET", f"/organizations/{organization_id}/accounts", 200, "1 активный счет")
    return result


@router.get("/accounts/{account_id}/transactions")
async def get_transactions(
    account_id: str,
    date_from: Annotated[str | None, Query(alias="from")] = None,
    date_to: Annotated[str | None, Query(alias="to")] = None,
    cursor: str | None = None,
) -> dict:
    transactions = [
        {"transactionId": "txn-1001", "accountId": account_id, "bookingDate": "2026-10-15", "documentDate": "2026-10-14", "direction": "DEBIT", "amount": {"value": 380000, "currency": "RUB"}, "counterparty": {"name": "ООО Продукт-Сибирь", "inn": "5407654321", "accountNumber": "40702810400000000002"}, "paymentPurpose": "Оплата поставки сырья по договору № 41"},
        {"transactionId": "txn-1002", "accountId": account_id, "bookingDate": "2026-10-10", "documentDate": "2026-10-10", "direction": "CREDIT", "amount": {"value": 1260000, "currency": "RUB"}, "counterparty": {"name": "ООО Офис-Парк", "inn": "5408123456", "accountNumber": "40702810800000000009"}, "paymentPurpose": "Оплата услуг питания за сентябрь"},
        {"transactionId": "txn-1003", "accountId": account_id, "bookingDate": "2026-10-05", "documentDate": "2026-10-05", "direction": "DEBIT", "amount": {"value": 420000, "currency": "RUB"}, "counterparty": {"name": "Аренда Центр", "inn": "5408333444", "accountNumber": "40702810900000000015"}, "paymentPurpose": "Аренда помещения за октябрь"},
    ]
    store.log("Customer Data", "GET", f"/accounts/{account_id}/transactions", 200, f"{len(transactions)} операции")
    return {"transactions": transactions, "period": {"from": date_from, "to": date_to}, "nextCursor": None}


@router.get("/organizations/{organization_id}/credit-obligations")
async def get_credit_obligations(organization_id: str) -> dict:
    result = {"obligations": [{
        "obligationId": "alfa-loan-77",
        "type": "WORKING_CAPITAL_LOAN",
        "originalAmount": 1_200_000,
        "outstandingAmount": 630_000,
        "monthlyPayment": 40_000,
        "nextPaymentDate": "2026-11-05",
        "status": "ACTIVE",
    }]}
    store.log("Customer Data", "GET", f"/organizations/{organization_id}/credit-obligations", 200, "1 обязательство в банке")
    return result

