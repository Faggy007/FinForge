# Диаграмма состояний заявки

Статусы `LoanApplication.status` (цифровой конвейер MVP):

```mermaid
stateDiagram-v2
    [*] --> DRAFT: drafts / restart-express
    DRAFT --> SUBMITTED: submit (+consent)
    SUBMITTED --> CHECKS_IN_PROGRESS: ФНС + БКИ
    CHECKS_IN_PROGRESS --> APPROVED: правила скоринга OK
    CHECKS_IN_PROGRESS --> APPROVED_WITH_CHANGES: лимит/срок скорректированы
    CHECKS_IN_PROGRESS --> NEED_MORE_DATA: не хватает данных
    CHECKS_IN_PROGRESS --> MANUAL_REVIEW: пограничный риск
    CHECKS_IN_PROGRESS --> REJECTED: отказ
    APPROVED --> ISSUED: sign (код 1234)
    APPROVED_WITH_CHANGES --> ISSUED: sign (код 1234)
    DRAFT --> CANCELLED: reset-demo / отмена
    SUBMITTED --> CANCELLED: reset-demo
    ISSUED --> [*]
```

## Скоринг vs решение

- **Скоринг** — балльная/правилная оценка риска по синтетическим факторам (история, нагрузка, проверки ФНС/БКИ).
- **Кредитное решение** — отдельный слой: продукт, сумма, срок, лимиты продукта, результат внешних проверок.
- Итог не бинарен: возможны `APPROVED_WITH_CHANGES`, `NEED_MORE_DATA`, `MANUAL_REVIEW`.

Подписание и выдача денег смоделированы (ПЭП-код `1234`, флаг `issued`, лимит в прогнозе). Реальные платежи и УКЭП не выполняются.
