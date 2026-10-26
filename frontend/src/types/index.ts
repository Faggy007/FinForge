export type Scenario = 'gap' | 'growth' | 'stable'
export type Tab = 'radar' | 'transactions' | 'simulation' | 'solutions' | 'application' | 'conveyor' | 'feed' | 'profile'
export type Horizon = 30 | 60 | 90
export type StressLevel = 0 | -10 | -20

export interface PaymentItem {
  id: string
  name: string
  subtitle: string
  date: string
  rawDate?: string
  amount: number
  type: 'income' | 'expense'
  category?: string
  canSplit?: boolean
  canFactor?: boolean
  isSplit?: boolean
  isFactored?: boolean
  isDeficitPeak?: boolean
  kind?: 'bank' | 'potential' | 'forecast'
  source?: string
  accountId?: string
  accountNumber?: string
  transactionId?: string
  matchStatus?: string
  paymentStatus?: string
  paymentStatusLabel?: string
}

export interface FeedEvent {
  id: string
  title: string
  desc: string
  amount?: string
  dateText: string
  timeText: string
  type?: string
  requiresAction?: boolean
  categories: string[]
  productCost?: string
}

export interface BankAccount {
  id: string
  name: string
  maskedNumber: string
  accountNumber?: string
  bankName?: string
  balance: number
  currency: string
  isPrimary?: boolean
}

export interface BalancesData {
  total: number
  currency: string
  monthDelta: number
  accounts: BankAccount[]
}

export interface CompanyData {
  id: string
  name: string
  inn: string
  kpp?: string
  ogrn?: string
  industry?: string | { name?: string; title?: string }
  businessAgeMonths?: number
  legalStatus?: string
  ceo?: string
  /** Полный номер р/с (для профиля / заявки) */
  accountNumber?: string
  /** Маска •••• 4821 — единый ярлык в UI */
  accountMasked?: string
  bankName?: string
}

export interface CashFlowSummary {
  potentialIncome: number
  potentialExpense: number
  potentialIncomeCount: number
  mandatoryExpenseCount: number
  currentDeficitSum?: number
}

export interface ReserveData {
  amount: number
  recommendedAmount: number
  coverageMonths: number
  status: string
}

export interface ForecastPoint {
  date: string
  balance: number
}

export interface ForecastDriver {
  eventId: string
  date: string
  impact: number
  title: string
}

export interface ForecastData {
  alarmLevel: string
  horizonDays: number
  minimumBalance: number
  minimumBalanceDate: string
  cashGapAmount?: number
  cashGapDate?: string
  recommendedReserve?: number
  summary: string
  points: ForecastPoint[]
  drivers?: ForecastDriver[]
  limitations: string[]
}

export interface Counterparty {
  id: string
  name: string
  inn: string
  role: string
  note: string
}

export interface DataSource {
  id: string
  code?: string
  name: string
  meta: string
  status: string
  detail: string
}

export interface ScoringFactor {
  name: string
  score: number
  maxScore?: number
  comment?: string
}

export interface NavTabItem {
  id: Tab
  label: string
}
