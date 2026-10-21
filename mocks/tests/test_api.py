import asyncio

import pytest
from fastapi import HTTPException

from app.main import app, health
from app.models import ConsentReference, CreditReportRequest, CreditSubject
from app.routers.credit_bureau import create_report
from app.routers.admin import list_scenarios
from app.state import store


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

