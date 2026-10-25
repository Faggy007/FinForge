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


class CustomerDataError(Exception):
    def __init__(self, message: str, status_code: int = 503):
        super().__init__(message)
        self.status_code = status_code


class CustomerDataClient:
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

    def _get(self, path: str, user_id: str, correlation_id: str, params: dict | None = None) -> Any:
        url = f"{self.base_url}{path}"
        try:
            client = _get_client(self.timeout)
            response = client.get(
                url,
                headers=self._headers(user_id, correlation_id),
                params=params,
            )
        except httpx.HTTPError as exc:
            raise CustomerDataError(f"Мок недоступен: {exc}") from exc

        if response.status_code >= 400:
            raise CustomerDataError(
                f"Customer Data вернул {response.status_code}",
                status_code=response.status_code,
            )
        return response.json()

    def get_organization(self, organization_id: str, user_id: str, correlation_id: str) -> dict:
        return self._get(
            f"/internal/customer-data/v1/organizations/{organization_id}",
            user_id,
            correlation_id,
        )

    def get_accounts(self, organization_id: str, user_id: str, correlation_id: str) -> list[dict]:
        payload = self._get(
            f"/internal/customer-data/v1/organizations/{organization_id}/accounts",
            user_id,
            correlation_id,
        )
        if isinstance(payload, list):
            return payload
        return payload.get("accounts") or payload.get("items") or []

    def get_transactions(
        self,
        account_id: str,
        user_id: str,
        correlation_id: str,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> list[dict]:
        params: dict[str, str | int] = {"limit": 100}
        if date_from:
            params["from"] = date_from
        if date_to:
            params["to"] = date_to

        transactions: list[dict] = []
        seen_cursors: set[str] = set()
        for _ in range(100):
            payload = self._get(
                f"/internal/customer-data/v1/accounts/{account_id}/transactions",
                user_id,
                correlation_id,
                params=params,
            )
            if isinstance(payload, list):
                transactions.extend(payload)
                break
            transactions.extend(payload.get("transactions") or payload.get("items") or [])
            next_cursor = payload.get("nextCursor")
            if next_cursor in (None, ""):
                break
            cursor = str(next_cursor)
            if cursor in seen_cursors:
                raise CustomerDataError("Customer Data вернул зацикленную пагинацию")
            seen_cursors.add(cursor)
            params["cursor"] = cursor
        else:
            raise CustomerDataError("Customer Data превысил лимит в 100 страниц")
        return transactions

    def get_credit_obligations(
        self, organization_id: str, user_id: str, correlation_id: str
    ) -> list[dict]:
        payload = self._get(
            f"/internal/customer-data/v1/organizations/{organization_id}/credit-obligations",
            user_id,
            correlation_id,
        )
        return payload.get("obligations") or payload.get("items") or []
