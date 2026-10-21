from typing import Literal

from pydantic import BaseModel, Field


class Money(BaseModel):
    value: float
    currency: str = "RUB"


class ProductQuoteRequest(BaseModel):
    organizationId: str
    productCode: str
    purpose: str
    requestedAmount: float = Field(gt=0)
    termMonths: int = Field(ge=1, le=120)
    calculationDate: str


class CompanyIdentity(BaseModel):
    organizationId: str
    inn: str
    ogrn: str


class CompanyCheckRequest(BaseModel):
    organization: CompanyIdentity
    applicationId: str
    requestedChecks: list[str] = Field(min_length=1)


class ConsentReference(BaseModel):
    consentId: str
    purpose: str
    issuedAt: str


class CreditSubject(BaseModel):
    type: Literal["LEGAL_ENTITY", "INDIVIDUAL_ENTREPRENEUR"]
    inn: str
    ogrn: str
    fullName: str


class CreditReportRequest(BaseModel):
    subject: CreditSubject
    consent: ConsentReference
    applicationId: str


class FinancingRequest(BaseModel):
    productCode: str
    quoteId: str
    purpose: str
    amount: float = Field(gt=0)
    termMonths: int = Field(ge=1, le=120)


class FinancialSnapshot(BaseModel):
    snapshotId: str
    averageMonthlyRevenue: float
    averageMonthlyExpenses: float
    existingMonthlyDebtPayments: float
    debtServiceCoverageRatio: float
    projectedMinimumBalance: float


class ExternalChecks(BaseModel):
    creditBureauReportId: str
    companyCheckId: str


class StressTest(BaseModel):
    scenario: str
    debtServiceCoverageRatio: float
    minimumBalance: float


class LoanApplicationRequest(BaseModel):
    applicationId: str
    organization: CompanyIdentity
    request: FinancingRequest
    financialSnapshot: FinancialSnapshot
    externalChecks: ExternalChecks
    stressTests: list[StressTest]
    consentIds: list[str] = Field(min_length=1)


class ScenarioActivation(BaseModel):
    scenarioId: str


class ConsentCreate(BaseModel):
    organizationId: str
    accepted: bool

