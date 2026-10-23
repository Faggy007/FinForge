import asyncio

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app, health
from app.models import ConsentReference, CreditReportRequest, CreditSubject
from app.routers.credit_bureau import create_report
from app.routers.admin import list_scenarios
from app.state import store


client = TestClient(app)
AUTH_HEADERS = {"Authorization": "Bearer demo-service-token"}


def test_health() -> None:
    assert asyncio.run(health())["status"] == "ok"


def test_openapi_contains_all_mock_groups() -> None:
    paths = app.openapi()["paths"]
    assert "/internal/customer-data/v1/organizations/{organization_id}" in paths
    assert "/internal/product-catalog/v1/quotes" in paths
    assert "/internal/company-verification/v1/checks" in paths
    assert "/internal/credit-bureau/v1/reports" in paths
    assert "/internal/loan-origination/v1/applications" in paths


def test_credit_report_requires_consent() -> None:
    store.reset()
    request = CreditReportRequest(
        subject=CreditSubject(type="LEGAL_ENTITY", inn="5401234567", ogrn="1235400000001", fullName="ООО Северная чашка"),
        consent=ConsentReference(consentId="missing", purpose="CREDIT_APPLICATION", issuedAt="2026-10-21T10:00:00+07:00"),
        applicationId="application-test",
    )
    with pytest.raises(HTTPException) as caught:
        asyncio.run(create_report(request))
    assert caught.value.status_code == 422


def test_scenarios_are_available() -> None:
    result = asyncio.run(list_scenarios())
    assert len(result["scenarios"]) >= 7


def test_customer_data_has_sufficient_transaction_history() -> None:
    response = client.get(
        "/internal/customer-data/v1/accounts/acc-4821/transactions",
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["page"]["total"] >= 60
    assert {item["direction"] for item in payload["transactions"]} == {"CREDIT", "DEBIT"}
    assert all(item["paymentPurpose"] for item in payload["transactions"])


def test_transactions_support_period_filter_and_cursor_pagination() -> None:
    first_page = client.get(
        "/internal/customer-data/v1/accounts/acc-4821/transactions",
        params={"from": "2026-09-01", "to": "2026-10-31", "limit": 5},
        headers=AUTH_HEADERS,
    )
    assert first_page.status_code == 200
    payload = first_page.json()
    assert payload["page"] == {"limit": 5, "returned": 5, "total": 17}
    assert payload["nextCursor"] == "5"
    assert all("2026-09-01" <= item["bookingDate"] <= "2026-10-31" for item in payload["transactions"])

    second_page = client.get(
        "/internal/customer-data/v1/accounts/acc-4821/transactions",
        params={"from": "2026-09-01", "to": "2026-10-31", "limit": 5, "cursor": payload["nextCursor"]},
        headers=AUTH_HEADERS,
    )
    assert second_page.status_code == 200
    assert not ({item["transactionId"] for item in payload["transactions"]} & {item["transactionId"] for item in second_page.json()["transactions"]})


def test_credit_obligation_contains_payment_schedule() -> None:
    response = client.get(
        "/internal/customer-data/v1/organizations/org-001/credit-obligations",
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 200
    obligation = response.json()["obligations"][0]
    assert obligation["nextPayment"] == obligation["schedule"][0]
    assert len(obligation["schedule"]) == 8

