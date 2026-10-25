from __future__ import annotations

from datetime import datetime, timezone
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


class ExternalServiceError(Exception):
    def __init__(self, message: str, status_code: int = 503):
        super().__init__(message)
        self.status_code = status_code


class ExternalChecksClient:
    def __init__(self, base_url: str | None = None, token: str | None = None, timeout: float = 20.0):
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
        json_body: dict | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        try:
            client = _get_client(self.timeout)
            response = client.request(
                method,
                url,
                headers=self._headers(user_id, correlation_id),
                json=json_body,
            )
        except httpx.HTTPError as exc:
            raise ExternalServiceError(f"Внешний сервис недоступен: {exc}") from exc
        if response.status_code >= 400:
            raise ExternalServiceError(
                f"{path} вернул {response.status_code}: {response.text[:200]}",
                status_code=response.status_code,
            )
        if not response.content:
            return {}
        return response.json()

    def register_consent(self, user_id: str, correlation_id: str, organization_id: str) -> dict:
        return self._request(
            "POST",
            "/mock-admin/v1/consents",
            user_id,
            correlation_id,
            json_body={"organizationId": organization_id, "accepted": True},
        )

    def start_company_check(
        self,
        user_id: str,
        correlation_id: str,
        *,
        organization_id: str,
        inn: str,
        ogrn: str,
        application_id: str,
    ) -> dict:
        return self._request(
            "POST",
            "/internal/company-verification/v1/checks",
            user_id,
            correlation_id,
            json_body={
                "organization": {
                    "organizationId": organization_id,
                    "inn": inn,
                    "ogrn": ogrn,
                },
                "applicationId": application_id,
                "requestedChecks": ["EGRUL", "FSSP", "ARBITRATION"],
            },
        )

    def get_company_check(self, user_id: str, correlation_id: str, check_id: str) -> dict:
        return self._request(
            "GET",
            f"/internal/company-verification/v1/checks/{check_id}",
            user_id,
            correlation_id,
        )

    def start_bureau_report(
        self,
        user_id: str,
        correlation_id: str,
        *,
        inn: str,
        ogrn: str,
        full_name: str,
        consent_id: str,
        application_id: str,
    ) -> dict:
        issued_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        return self._request(
            "POST",
            "/internal/credit-bureau/v1/reports",
            user_id,
            correlation_id,
            json_body={
                "subject": {
                    "type": "LEGAL_ENTITY",
                    "inn": inn,
                    "ogrn": ogrn,
                    "fullName": full_name,
                },
                "consent": {
                    "consentId": consent_id,
                    "purpose": "CREDIT_APPLICATION",
                    "issuedAt": issued_at,
                },
                "applicationId": application_id,
            },
        )

    def get_bureau_report(self, user_id: str, correlation_id: str, request_id: str) -> dict:
        return self._request(
            "GET",
            f"/internal/credit-bureau/v1/reports/{request_id}",
            user_id,
            correlation_id,
        )

    def submit_loan_application(self, user_id: str, correlation_id: str, payload: dict) -> dict:
        return self._request(
            "POST",
            "/internal/loan-origination/v1/applications",
            user_id,
            correlation_id,
            json_body=payload,
        )

    def get_loan_application(self, user_id: str, correlation_id: str, external_id: str) -> dict:
        return self._request(
            "GET",
            f"/internal/loan-origination/v1/applications/{external_id}",
            user_id,
            correlation_id,
        )

    def sign_loan_application(self, user_id: str, correlation_id: str, external_id: str) -> dict:
        return self._request("POST", f"/internal/loan-origination/v1/applications/{external_id}/sign", user_id, correlation_id)

    def issue_loan_application(self, user_id: str, correlation_id: str, external_id: str) -> dict:
        return self._request("POST", f"/internal/loan-origination/v1/applications/{external_id}/issue", user_id, correlation_id)
