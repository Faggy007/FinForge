from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

HEADERS = {
    "X-User-Id": "user-731",
    "X-Organization-Id": "org-1842",
    "X-Correlation-Id": "test-e2e-correlation",
}


def test_e2e_dashboard_and_event_lifecycle():
    dash_resp = client.get(
        "/api/dashboard?forecastDays=60&stressPercent=0",
        headers=HEADERS,
    )
    assert dash_resp.status_code == 200
    dash_data = dash_resp.json()
    assert "forecast" in dash_data
    assert dash_data["forecast"]["alarmLevel"] in {
        "CRITICAL_DEFICIT",
        "INFLOW_DEPENDENT",
        "LOW_RESERVE",
        "READY_FOR_GROWTH",
    }
    assert "upcomingEvents" in dash_data
    assert "calendarOperations" in dash_data

    create_resp = client.post(
        "/api/cash-flow/events",
        headers=HEADERS,
        json={
            "title": "Закупка сырья для цеха",
            "amount": 320000,
            "type": "EXPENSE",
            "date": "2026-11-22",
            "category": "SUPPLIER",
            "counterpartyName": "ООО Металл-Снаб",
        },
    )
    assert create_resp.status_code == 201
    created_data = create_resp.json()
    event_id = created_data["event"]["id"]
    assert created_data["event"]["title"] == "Закупка сырья для цеха"
    assert created_data["event"]["amount"] == 320000
    assert "forecast" in created_data

    patch_resp = client.patch(
        f"/api/cash-flow/events/{event_id}",
        headers=HEADERS,
        json={
            "amount": 350000,
            "title": "Закупка сырья для цеха (скорректировано)",
        },
    )
    assert patch_resp.status_code == 200
    patched_data = patch_resp.json()
    assert patched_data["event"]["amount"] == 350000
    assert patched_data["event"]["title"] == "Закупка сырья для цеха (скорректировано)"

    list_resp = client.get("/api/cash-flow/events", headers=HEADERS)
    assert list_resp.status_code == 200
    events = list_resp.json()["items"]
    assert any(e["id"] == event_id for e in events)


def test_e2e_simulation_and_clock():
    scenarios_resp = client.get("/api/cash-flow/simulation/scenarios")
    assert scenarios_resp.status_code == 200
    scenarios = scenarios_resp.json()["items"]
    assert len(scenarios) >= 4

    sim_resp = client.post(
        "/api/cash-flow/simulation/run",
        headers=HEADERS,
        json={
            "scenario": "contract",
            "potentialDate": "2026-10-24",
            "bankDate": "2026-10-24",
            "amount": 750000,
            "title": "Оплата по договору №128",
            "counterpartyName": "ООО ДомПроект",
            "reference": "Договор №128",
            "autoMatch": True,
            "createPotential": True,
        },
    )
    assert sim_resp.status_code == 201
    sim_data = sim_resp.json()
    assert sim_data["autoMatched"] is True
    assert sim_data["candidate"]["score"] >= 65

    clock_resp = client.get("/api/cash-flow/simulation/clock")
    assert clock_resp.status_code == 200
    original_date = clock_resp.json()["currentDate"]

    try:
        set_clock_resp = client.put(
            "/api/cash-flow/simulation/clock",
            headers=HEADERS,
            json={"currentDate": "2026-11-10"},
        )
        assert set_clock_resp.status_code == 200
        assert set_clock_resp.json()["currentDate"] == "2026-11-10"

        dash_resp = client.get("/api/dashboard?forecastDays=60&stressPercent=0", headers=HEADERS)
        assert dash_resp.status_code == 200
    finally:
        client.put(
            "/api/cash-flow/simulation/clock",
            headers=HEADERS,
            json={"currentDate": original_date},
        )


def test_api_validation_errors():
    resp_invalid_days = client.get(
        "/api/dashboard?forecastDays=45",
        headers=HEADERS,
    )
    assert resp_invalid_days.status_code == 400
    assert resp_invalid_days.json()["detail"]["code"] == "INVALID_FORECAST_DAYS"

    resp_invalid_stress = client.get(
        "/api/dashboard?forecastDays=60&stressPercent=15",
        headers=HEADERS,
    )
    assert resp_invalid_stress.status_code == 400
    assert resp_invalid_stress.json()["detail"]["code"] == "INVALID_STRESS"

    resp_negative_amount = client.post(
        "/api/cash-flow/events",
        headers=HEADERS,
        json={
            "title": "Некорректная сумма",
            "amount": -500,
            "type": "EXPENSE",
            "date": "2026-11-20",
        },
    )
    assert resp_negative_amount.status_code == 422

    resp_invalid_type = client.post(
        "/api/cash-flow/events",
        headers=HEADERS,
        json={
            "title": "Некорректный тип",
            "amount": 10000,
            "type": "UNKNOWN_TYPE",
            "date": "2026-11-20",
        },
    )
    assert resp_invalid_type.status_code == 422

    resp_not_found = client.patch(
        "/api/cash-flow/events/event-non-existent-9999",
        headers=HEADERS,
        json={"amount": 50000},
    )
    assert resp_not_found.status_code == 404
    assert resp_not_found.json()["detail"]["code"] == "EVENT_NOT_FOUND"

def test_active_application_endpoints():
    resp_credit = client.get("/api/credit-applications/active", headers=HEADERS)
    assert resp_credit.status_code == 200
    resp_loan = client.get("/api/loan-applications/active", headers=HEADERS)
    assert resp_loan.status_code == 200

def test_health_endpoints():
    resp_root_health = client.get("/health")
    assert resp_root_health.status_code == 200
    assert resp_root_health.json()["status"] == "ok"
    resp_api_health = client.get("/api/health")
    assert resp_api_health.status_code == 200
    assert resp_api_health.json()["status"] == "ok"

