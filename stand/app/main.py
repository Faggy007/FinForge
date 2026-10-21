import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles


MOCKS_BASE_URL = os.getenv("MOCKS_BASE_URL", "http://127.0.0.1:8001")
SERVICE_HEADERS = {"Authorization": "Bearer demo-service-token"}

app = FastAPI(
    title="Smart Credit Cabinet — Test Stand",
    version="0.2.0",
    description="Тестовый интерфейс и HTTP-клиент отдельного сервера моков.",
)


async def mocks_request(method: str, path: str, **kwargs) -> httpx.Response:
    try:
        async with httpx.AsyncClient(base_url=MOCKS_BASE_URL, timeout=10) as client:
            return await client.request(method, path, **kwargs)
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail={
            "code": "MOCKS_UNAVAILABLE",
            "message": f"Сервер моков недоступен: {exc}",
        }) from exc


def pass_response(response: httpx.Response) -> Response:
    try:
        content = response.json()
    except ValueError:
        return Response(content=response.content, status_code=response.status_code, media_type=response.headers.get("content-type"))
    return JSONResponse(content=content, status_code=response.status_code)


@app.get("/health", tags=["System"])
async def health() -> dict:
    response = await mocks_request("GET", "/health")
    return {"status": "ok", "service": "test-stand", "mocks": response.json() if response.is_success else "unavailable"}


@app.api_route("/internal/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], tags=["Mock proxy"])
async def proxy_internal(path: str, request: Request) -> Response:
    body = await request.body()
    headers = {
        "Authorization": request.headers.get("Authorization", SERVICE_HEADERS["Authorization"]),
        "X-Correlation-Id": request.headers.get("X-Correlation-Id", "test-stand"),
        "Content-Type": request.headers.get("Content-Type", "application/json"),
    }
    response = await mocks_request(
        request.method,
        f"/internal/{path}",
        params=request.query_params,
        content=body or None,
        headers=headers,
    )
    return pass_response(response)


@app.get("/api/demo/scenarios", tags=["Demo"])
async def list_scenarios() -> Response:
    return pass_response(await mocks_request("GET", "/mock-admin/v1/scenarios"))


@app.post("/api/demo/scenario", tags=["Demo"])
async def activate_scenario(request: Request) -> Response:
    return pass_response(await mocks_request("POST", "/mock-admin/v1/scenarios/activate", content=await request.body(), headers={"Content-Type": "application/json"}))


@app.post("/api/demo/consents", tags=["Demo"])
async def create_consent(request: Request) -> Response:
    return pass_response(await mocks_request("POST", "/mock-admin/v1/consents", content=await request.body(), headers={"Content-Type": "application/json"}))


@app.get("/api/demo/dashboard", tags=["Demo"])
async def dashboard() -> dict:
    scenarios_response = await mocks_request("GET", "/mock-admin/v1/scenarios")
    scenarios_response.raise_for_status()
    scenarios = scenarios_response.json()
    active_id = scenarios["activeScenario"]
    scenario = next(item for item in scenarios["scenarios"] if item["id"] == active_id)
    purpose = "EQUIPMENT" if active_id == "growth-approved" else "WORKING_CAPITAL"
    products_response = await mocks_request("GET", "/internal/product-catalog/v1/products", params={"segment": "MICRO", "purpose": purpose}, headers=SERVICE_HEADERS)
    products_response.raise_for_status()
    return {
        "organization": {"organizationId": "org-1842", "name": "ООО Северная чашка", "inn": "5401234567", "industry": "Кафе и общественное питание"},
        "balance": 1_180_000,
        "monthlyRevenue": 3_200_000,
        "monthlyExpenses": 2_760_000,
        "cashGap": {"detected": active_id != "growth-approved", "date": "2026-11-02", "amount": 740_000},
        "purpose": purpose,
        "requestedAmount": 2_800_000 if purpose == "EQUIPMENT" else 1_200_000,
        "termMonths": 36 if purpose == "EQUIPMENT" else 12,
        "products": products_response.json()["products"],
        "scenario": scenario,
    }


@app.get("/api/demo/state", tags=["Demo"])
async def state() -> Response:
    return pass_response(await mocks_request("GET", "/mock-admin/v1/state"))


@app.post("/api/demo/reset", tags=["Demo"])
async def reset() -> Response:
    return pass_response(await mocks_request("POST", "/mock-admin/v1/reset"))


STATIC_DIR = Path(__file__).parent.parent / "static"
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")

