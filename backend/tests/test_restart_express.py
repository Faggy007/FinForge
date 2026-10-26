from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)
HEADERS = {
    "X-User-Id": "user-731",
    "X-Organization-Id": "org-1842",
    "X-Session-Id": "session-501",
}


def test_restart_express_cancels_issued_and_returns_fresh_decision():
    # Первая заявка на допустимую сумму → одобрение
    draft = client.post(
        "/api/loan-applications/drafts",
        headers={**HEADERS, "Idempotency-Key": "restart-1"},
        json={
            "productCode": "OVERDRAFT",
            "amount": 800_000,
            "termMonths": 1,
            "termDays": 30,
            "purpose": "CASH_GAP",
            "purposeDescription": "тест",
            "source": "EXPRESS",
        },
    )
    assert draft.status_code == 201, draft.text
    app_id = draft.json()["applicationId"]

    consent = client.post(
        f"/api/loan-applications/{app_id}/consents",
        headers={**HEADERS, "Idempotency-Key": "restart-1c"},
        json={"accepted": True, "type": "CREDIT_BUREAU_REQUEST"},
    )
    assert consent.status_code == 201, consent.text

    submitted = client.post(
        f"/api/loan-applications/{app_id}/submit",
        headers={**HEADERS, "Idempotency-Key": "restart-1s"},
    )
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["status"] in {"APPROVED", "APPROVED_WITH_CHANGES", "REJECTED", "ISSUED"}

    if submitted.json()["status"] in {"APPROVED", "APPROVED_WITH_CHANGES"}:
        signed = client.post(
            f"/api/loan-applications/{app_id}/sign",
            headers={**HEADERS, "Idempotency-Key": "restart-1sign"},
        )
        assert signed.status_code == 200, signed.text
        assert signed.json()["status"] == "ISSUED"

    # Перезапуск на завышенную сумму → старая ISSUED отменяется, новая REJECTED
    restarted = client.post(
        "/api/loan-applications/restart-express",
        headers={**HEADERS, "Idempotency-Key": "restart-2"},
        json={"amount": 9_800_000, "termDays": 30, "productCode": "OVERDRAFT"},
    )
    assert restarted.status_code == 200, restarted.text
    body = restarted.json()
    assert body["restarted"] is True
    assert body["cancelledApplications"] >= 1
    assert body["status"] == "REJECTED"
    assert body["applicationId"] != app_id

    active = client.get("/api/loan-applications/active", headers=HEADERS)
    assert active.status_code == 200
    active_app = active.json()["application"]
    assert active_app is not None
    assert active_app["id"] == body["applicationId"]
    assert active_app["status"] == "REJECTED"

    dashboard = client.get("/api/dashboard?days=60", headers=HEADERS)
    assert dashboard.status_code == 200
    assert dashboard.json()["overrides"]["isOverdraftActive"] is False
