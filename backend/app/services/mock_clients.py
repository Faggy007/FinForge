"""HTTP-клиенты к mocks.

Не парсить «сырой JSON из файлов» — только HTTP на MOCKS_BASE_URL.
Когда контракты стабилизируются, сюда добавить типизированные ответы.
"""

from httpx import AsyncClient

from app.config import settings


def mocks_client() -> AsyncClient:
    return AsyncClient(base_url=settings.mocks_base_url, timeout=30.0)
