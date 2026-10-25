# Модель данных (SQLite ledger)

Основные таблицы SQLAlchemy (`backend/app/db/models.py`):

| Сущность | Таблица | Смысл |
|----------|--------|-------|
| CalendarEvent | `calendar_events` | План платежей / потенциал |
| EventMatch | `event_matches` | Сверка потенциал↔факт |
| LedgerTransaction | `ledger_transactions` | Факт выписки |
| BankAccount | `bank_accounts` | Остатки счетов |
| Counterparty | `counterparties` | Контрагенты |
| FeedEvent | `feed_events` | Лента кабинета |
| SyncState | `sync_state` | Seed / дата симуляции |
| FinancingIntent / Recommendation / Selection / Simulation | `financing_*` | Подбор финансирования |
| LoanApplication | `loan_applications` | Заявка конвейера |

Связь процесса:

```text
Org → Accounts → Transactions → Matches → CalendarEvents
Org → FeedEvents
Org → FinancingRecommendation → FinancingSelection → LoanApplication
LoanApplication(ISSUED) → liquidity limit → Forecast points
```

Файл БД по умолчанию: `backend/data/app.db` (в Docker — volume `backend-data`).
