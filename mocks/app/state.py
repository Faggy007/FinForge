from copy import deepcopy
from datetime import datetime, timedelta, timezone
from uuid import uuid4


NOVOSIBIRSK = timezone(timedelta(hours=7))


SCENARIOS = {
    "cash-gap-approved": {
        "label": "Кассовый разрыв — одобрение",
        "description": "Стабильная компания, разрыв 740 тыс. ₽, кредитная линия одобрена.",
        "companyRisk": "LOW",
        "creditHistory": "GOOD",
        "decision": "APPROVED",
        "approvedAmount": 1_200_000,
        "legalBlock": False,
        "overdueDays": 0,
    },
    "growth-approved": {
        "label": "Покупка оборудования — одобрение",
        "description": "Инвестиционный проект выдерживает стресс-сценарий.",
        "companyRisk": "LOW",
        "creditHistory": "EXCELLENT",
        "decision": "APPROVED",
        "approvedAmount": 2_800_000,
        "legalBlock": False,
        "overdueDays": 0,
    },
    "approved-with-changes": {
        "label": "Одобрение с изменениями",
        "description": "Запрошенный лимит снижен с учетом денежного потока.",
        "companyRisk": "MEDIUM",
        "creditHistory": "GOOD",
        "decision": "APPROVED_WITH_CHANGES",
        "approvedAmount": 800_000,
        "legalBlock": False,
        "overdueDays": 0,
    },
    "need-more-data": {
        "label": "Нужны документы",
        "description": "Для решения нужен договор или счет на оборудование.",
        "companyRisk": "LOW",
        "creditHistory": "GOOD",
        "decision": "NEED_MORE_DATA",
        "approvedAmount": 0,
        "legalBlock": False,
        "overdueDays": 0,
    },
    "manual-review": {
        "label": "Ручное рассмотрение",
        "description": "Пограничная нагрузка требует решения кредитного эксперта.",
        "companyRisk": "MEDIUM",
        "creditHistory": "SATISFACTORY",
        "decision": "MANUAL_REVIEW",
        "approvedAmount": 0,
        "legalBlock": False,
        "overdueDays": 12,
    },
    "rejected-credit-history": {
        "label": "Отказ — кредитная история",
        "description": "Существенная действующая просрочка.",
        "companyRisk": "LOW",
        "creditHistory": "CRITICAL",
        "decision": "REJECTED",
        "approvedAmount": 0,
        "legalBlock": False,
        "overdueDays": 94,
    },
    "rejected-company-risk": {
        "label": "Отказ — юридический риск",
        "description": "Обнаружен блокирующий признак банкротства.",
        "companyRisk": "CRITICAL",
        "creditHistory": "GOOD",
        "decision": "REJECTED",
        "approvedAmount": 0,
        "legalBlock": True,
        "overdueDays": 0,
    },
}


class Store:
    def __init__(self) -> None:
        self.active_scenario = "cash-gap-approved"
        self.company_checks: dict[str, dict] = {}
        self.credit_reports: dict[str, dict] = {}
        self.loan_applications: dict[str, dict] = {}
        self.consents: dict[str, dict] = {}
        self.activity: list[dict] = []

    @property
    def scenario(self) -> dict:
        return SCENARIOS[self.active_scenario]

    def reset(self) -> None:
        self.company_checks.clear()
        self.credit_reports.clear()
        self.loan_applications.clear()
        self.consents.clear()
        self.activity.clear()

    def activate(self, scenario_id: str) -> None:
        self.active_scenario = scenario_id
        self.reset()

    def new_id(self, prefix: str) -> str:
        return f"{prefix}-{uuid4().hex[:8]}"

    def now(self) -> str:
        return datetime.now(NOVOSIBIRSK).isoformat(timespec="seconds")

    def log(self, service: str, method: str, path: str, status: int, summary: str) -> None:
        self.activity.insert(0, {
            "id": self.new_id("evt"),
            "at": self.now(),
            "service": service,
            "method": method,
            "path": path,
            "status": status,
            "summary": summary,
        })
        self.activity[:] = self.activity[:100]

    def snapshot(self) -> dict:
        return deepcopy({
            "activeScenario": self.active_scenario,
            "checks": self.company_checks,
            "reports": self.credit_reports,
            "applications": self.loan_applications,
            "consents": self.consents,
            "activity": self.activity,
        })


store = Store()

