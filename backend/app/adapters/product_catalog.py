from __future__ import annotations

from typing import Any

import httpx

from app.config import settings

_client: httpx.Client | None = None


def _get_client(timeout: float) -> httpx.Client:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.Client(
            timeout=timeout,
            limits=httpx.Limits(max_keepalive_connections=20, max_connections=50),
        )
    return _client


class ProductCatalogError(Exception):
    def __init__(self, message: str, status_code: int = 503):
        super().__init__(message)
        self.status_code = status_code


class ProductCatalogClient:
    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        timeout: float = 15.0,
    ):
        self.base_url = (base_url or settings.mocks_base_url).rstrip("/")
        self.token = token or settings.mocks_service_token
        self.timeout = timeout

    def _headers(self, user_id: str, correlation_id: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "X-User-Id": user_id,
            "X-Correlation-Id": correlation_id,
        }

    def _request(
        self,
        method: str,
        path: str,
        user_id: str,
        correlation_id: str,
        *,
        params: dict | None = None,
        json_body: dict | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        try:
            client = _get_client(self.timeout)
            response = client.request(
                method,
                url,
                headers=self._headers(user_id, correlation_id),
                params=params,
                json=json_body,
            )
        except httpx.HTTPError as exc:
            raise ProductCatalogError(f"Каталог продуктов недоступен: {exc}") from exc

        if response.status_code >= 400:
            raise ProductCatalogError(
                f"Product Catalog вернул {response.status_code}",
                status_code=response.status_code,
            )
        return response.json()

    def list_products(
        self,
        user_id: str,
        correlation_id: str,
        *,
        segment: str = "MICRO",
        purpose: str | None = None,
    ) -> list[dict]:
        params: dict[str, str] = {"segment": segment}
        if purpose:
            params["purpose"] = purpose
        payload = self._request(
            "GET",
            "/internal/product-catalog/v1/products",
            user_id,
            correlation_id,
            params=params,
        )
        return payload.get("products") or []

    def create_quote(
        self,
        user_id: str,
        correlation_id: str,
        *,
        organization_id: str,
        product_code: str,
        purpose: str,
        requested_amount: int,
        term_months: int,
        calculation_date: str,
    ) -> dict:
        return self._request(
            "POST",
            "/internal/product-catalog/v1/quotes",
            user_id,
            correlation_id,
            json_body={
                "organizationId": organization_id,
                "productCode": product_code,
                "purpose": purpose,
                "requestedAmount": requested_amount,
                "termMonths": term_months,
                "calculationDate": calculation_date,
            },
        )
