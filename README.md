# Моки и тестовый стенд умного кредитного кабинета

В корне проекта находятся два независимых приложения:

- `mocks/` — сервер моков на порту `8001`;
- `stand/` — тестовый интерфейс и HTTP-прокси на порту `8000`.

Стенд обращается к мокам только по HTTP через `http://127.0.0.1:8001`. Поэтому вместо стенда к мокам можно подключить реальное приложение.

## Запуск

Только моки:

```powershell
.\start-mocks.ps1
```

Только стенд, если моки уже запущены отдельно:

```powershell
.\start-stand.ps1
```

Моки и стенд вместе:

```powershell
.\start-mocks-and-stand.ps1
```

Каждый стартовый скрипт сначала завершает старый процесс, занимающий его порт.

## Остановка

```powershell
.\stop-mocks.ps1   # только порт 8001
.\stop-stand.ps1   # только порт 8000
.\stop-all.ps1     # оба сервера
```

## Адреса

- интерфейс стенда: http://127.0.0.1:8000
- OpenAPI стенда: http://127.0.0.1:8000/docs
- API моков: http://127.0.0.1:8001
- OpenAPI моков: http://127.0.0.1:8001/docs
- healthcheck моков: http://127.0.0.1:8001/health

## Сервисы моков

- Customer Data: `/internal/customer-data/v1`
- Product Catalog: `/internal/product-catalog/v1`
- Company Verification: `/internal/company-verification/v1`
- Credit Bureau Gateway: `/internal/credit-bureau/v1`
- Loan Origination: `/internal/loan-origination/v1`

Служебные методы сценариев находятся под `/mock-admin/v1` и предназначены только для разработки и демонстрации.

## Тесты моков

```powershell
$env:PYTHONPATH = (Resolve-Path 'mocks\.vendor').Path
Set-Location 'mocks'
& 'C:\Users\Blesk\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m pytest -q
```
