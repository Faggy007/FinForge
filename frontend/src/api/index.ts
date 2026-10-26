import type {
  BalancesData,
  CashFlowSummary,
  CompanyData,
  ForecastData,
  ReserveData,
} from '../types'
import { safeRandomUUID } from '../utils/formatters'

const BASE_URL = '/api'

function parseApiErrorMessage(status: number, body: string): string {
  try {
    const parsed = JSON.parse(body)
    const detail = parsed?.detail
    if (typeof detail === 'string' && detail.trim()) return detail
    if (detail && typeof detail === 'object') {
      if (typeof detail.message === 'string' && detail.message.trim()) return detail.message
      if (typeof detail.code === 'string' && detail.code.trim()) return detail.code
    }
    if (typeof parsed?.message === 'string' && parsed.message.trim()) return parsed.message
  } catch {
    /* plain text */
  }
  const trimmed = body.trim()
  if (trimmed) return trimmed.slice(0, 240)
  return `Ошибка сервера (${status})`
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const headers = {
    'Content-Type': 'application/json',
    'X-Correlation-Id': safeRandomUUID(),
    ...(options.headers || {}),
  }

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(parseApiErrorMessage(response.status, errorText))
  }

  return response.json()
}

export interface DashboardData {
  generatedAt: string
  dataFreshness: {
    status: string
    lastSyncAt: string
  }
  company: CompanyData
  balances: BalancesData
  cashFlowSummary: CashFlowSummary
  reserve: ReserveData
  forecast: ForecastData
  upcomingEvents: Array<{
    id: string
    name?: string
    title?: string
    subtitle?: string
    date: string
    amount: number
    type: string
    category?: string
    canSplit?: boolean
    isSplit?: boolean
    canFactor?: boolean
    isFactored?: boolean
    isDeficitPeak?: boolean
    matchStatus?: string
    paymentStatus?: string
    paymentStatusLabel?: string
  }>
  calendarOperations?: Array<{
    id: string
    transactionId?: string
    name?: string
    title?: string
    subtitle?: string
    date: string
    amount: number
    type: string
    category?: string
    source?: string
    kind?: 'bank' | 'potential'
    accountId?: string
    accountNumber?: string
    canSplit?: boolean
    canFactor?: boolean
    matchStatus?: string
    paymentStatus?: string
    paymentStatusLabel?: string
  }>
  cashFlowHistory?: Array<{
    month: string
    income: number
    expense: number
    netCashFlow: number
  }>
  activeApplication: any
  overrides?: {
    isOverdraftActive?: boolean
    liquidityLimit?: number
    gapResolved?: boolean
    isPaymentSplit?: boolean
    isFactored?: boolean
    stressLevel?: number
    horizonDays?: number
    activeScenario?: string
  }
  feed: Array<{
    id: string
    title: string
    description?: string
    desc?: string
    amount?: string
    createdAt?: string
    dateText?: string
    timeText?: string
    categories?: string[]
  }>
  limitations: string[]
}

export const api = {
  async getDashboard(forecastDays = 60, stressPercent = 0): Promise<DashboardData> {
    return request<DashboardData>(
      `/dashboard?forecastDays=${forecastDays}&stressPercent=${Math.abs(stressPercent)}`
    )
  },

  async syncDashboard(): Promise<{ status?: string; syncedAt?: string; completedAt?: string }> {
    return request('/dashboard/sync', {
      method: 'POST',
    })
  },

  async resetDemo(scenario: 'gap' | 'growth' | 'stable' = 'gap') {
    return request<{
      status: string
      scenario: string
      cancelledApplications: number
      restoredEvents: number
      removedExtraEvents: number
      availableBalance: number
    }>(`/dashboard/reset-demo?scenario=${scenario}`, { method: 'POST' })
  },

  async getForecast(days = 60, stressPercent = 0) {
    return request(
      `/forecast?days=${days}&stressPercent=${Math.abs(stressPercent)}`
    )
  },

  async getCashFlowEvents(from?: string, to?: string) {
    const params = new URLSearchParams()
    if (from) params.set('from', from)
    if (to) params.set('to', to)
    const query = params.toString() ? `?${params.toString()}` : ''
    return request<{ items: any[]; asOfDate?: string }>(`/cash-flow/events${query}`)
  },

  async downloadPaymentRegisterExcel() {
    const response = await fetch(`${BASE_URL}/cash-flow/export.xlsx`, {
      headers: {
        'X-Correlation-Id': safeRandomUUID(),
      },
    })
    if (!response.ok) {
      const errorText = await response.text()
      throw new Error(`Не удалось выгрузить Excel: ${errorText || response.status}`)
    }
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    const stamp = new Date().toISOString().slice(0, 10)
    anchor.href = url
    anchor.download = `payment-register-${stamp}.xlsx`
    anchor.click()
    URL.revokeObjectURL(url)
  },

  async getCashFlowMatchCandidates(eventId: string) {
    return request<{ event: any; items: any[] }>(`/cash-flow/events/${eventId}/match-candidates`)
  },

  async matchCashFlowEvent(eventId: string, transactionId: string, matchedAmount?: number) {
    return request(`/cash-flow/events/${eventId}/matches`, {
      method: 'POST',
      body: JSON.stringify({ transactionId, matchedAmount }),
    })
  },

  async getSimulationScenarios() {
    return request<{ items: any[] }>('/cash-flow/simulation/scenarios')
  },

  async getSimulationClock() {
    return request<{ currentDate: string }>('/cash-flow/simulation/clock')
  },

  async setSimulationClock(currentDate: string) {
    return request<{ previousDate: string; currentDate: string }>('/cash-flow/simulation/clock', {
      method: 'PUT',
      body: JSON.stringify({ currentDate }),
    })
  },

  async runSimulation(payload: Record<string, any>) {
    return request<any>('/cash-flow/simulation/run', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  async applyRiskScenario(level: 'critical' | 'dependent' | 'low_reserve' | 'growth' | 'normal') {
    return request<any>(`/cash-flow/simulation/risk-scenarios/${level}`, { method: 'POST' })
  },

  async addCashFlowEvent(payload: {
    title: string
    amount: number
    type: string
    date: string
    category?: string
    flexibility?: string
    requirement?: string
  }) {
    let formattedDate = payload.date
    if (!formattedDate.includes('-')) {
      const year = new Date().getFullYear()
      formattedDate = `${year}-11-${payload.date.slice(0, 2).padStart(2, '0')}`
    } else if (formattedDate.length === 5) {
      const year = new Date().getFullYear()
      formattedDate = `${year}-${formattedDate}`
    }

    return request('/cash-flow/events', {
      method: 'POST',
      body: JSON.stringify({
        title: payload.title,
        amount: Math.abs(payload.amount),
        type: payload.type.toUpperCase(),
        date: formattedDate,
        category: payload.category || (payload.type.toLowerCase() === 'income' ? 'OTHER' : 'SUPPLIER'),
        flexibility: payload.flexibility,
        requirement: payload.requirement,
      }),
    })
  },

  async updateCashFlowEvent(eventId: string, updates: Record<string, any>) {
    return request(`/cash-flow/events/${eventId}`, {
      method: 'PATCH',
      body: JSON.stringify(updates),
    })
  },

  async getCashFlowAnalytics(months = 6) {
    return request(`/analytics/cash-flow?months=${months}`)
  },

  async getRecommendations() {
    return request<{ items: any[] }>('/financing/recommendations')
  },

  async searchOptions(payload: { recommendationId?: string; intentId?: string }) {
    return request<{ selectionId: string; options: any[]; disclaimer?: string }>('/financing/options/search', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  async createIntent(payload: {
    purpose: string
    requestedAmount?: number
    projectCost?: number
    ownContribution?: number
    description?: string
  }) {
    return request('/financing/intents', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  async createSimulation(payload: Record<string, any>) {
    return request<any>('/financing/simulations', {
      method: 'POST',
      headers: { 'Idempotency-Key': safeRandomUUID() },
      body: JSON.stringify(payload),
    })
  },

  async createDraft(payload: Record<string, any>) {
    return request<any>('/loan-applications/drafts', {
      method: 'POST',
      headers: { 'Idempotency-Key': safeRandomUUID() },
      body: JSON.stringify(payload),
    })
  },

  async createApplication(payload: Record<string, any>) {
    const simulation = await this.createSimulation({
      productCode: payload.productType || payload.productCode || 'OVERDRAFT',
      productName: payload.productName || 'Овердрафт «Экспресс»',
      amount: payload.amount || 860000,
      termMonths: payload.termMonths || 1,
      purpose: payload.purpose || 'CASH_GAP',
    })
    return this.createDraft({
      simulationId: simulation.simulationId,
      source: payload.source || 'EXPRESS',
      purposeDescription: payload.description || payload.productName,
      termDays: payload.termDays,
    })
  },

  async restartExpressSimulation(payload: {
    amount: number
    termDays?: number
    termMonths?: number
    productCode?: string
  }) {
    return request<{
      applicationId: string
      status: string
      cancelledApplications?: number
      restarted?: boolean
      application?: any
    }>('/loan-applications/restart-express', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  async patchApplication(applicationId: string, payload: Record<string, any>) {
    return request(`/loan-applications/${applicationId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  async acceptConsent(applicationId: string) {
    return request(`/loan-applications/${applicationId}/consents`, {
      method: 'POST',
      headers: { 'Idempotency-Key': safeRandomUUID() },
      body: JSON.stringify({ type: 'CREDIT_BUREAU_REQUEST', accepted: true }),
    })
  },

  async reviewApplication(applicationId: string) {
    return request(`/loan-applications/${applicationId}/review`)
  },

  async submitApplication(applicationId: string) {
    return request(`/loan-applications/${applicationId}/submit`, {
      method: 'POST',
      headers: { 'Idempotency-Key': safeRandomUUID() },
    })
  },

  async getApplication(applicationId: string) {
    return request(`/loan-applications/${applicationId}`)
  },

  async signApplication(applicationId: string) {
    return request(`/loan-applications/${applicationId}/sign`, {
      method: 'POST',
      headers: { 'Idempotency-Key': safeRandomUUID() },
    })
  },

  async getActiveApplication() {
    const data: any = await request('/credit-applications/active')
    return data?.application || data
  },

  async getFeed(limit = 10) {
    return request(`/feed?limit=${limit}`)
  },

  async checkHealth(): Promise<boolean> {
    try {
      const res = await fetch('/api/health').catch(() => fetch('/health'))
      return res.ok
    } catch {
      return false
    }
  },

  async getCounterparties() {
    return request<{ items: Array<{ id: string; name: string; inn: string; role: string; note: string }> }>(
      '/organization/counterparties'
    )
  },

  async createCounterparty(payload: { name: string; inn: string; role?: string; note?: string }) {
    return request<{ item: any }>('/organization/counterparties', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  async deleteCounterparty(id: string) {
    return request(`/organization/counterparties/${id}`, { method: 'DELETE' })
  },

  async getDataSources() {
    return request<{
      items: Array<{ id: string; code: string; name: string; meta: string; status: string; detail: string }>
    }>('/organization/data-sources')
  },

  async toggleDataSource(sourceId: string) {
    return request<{ item: any }>(`/organization/data-sources/${sourceId}/toggle`, {
      method: 'POST',
    })
  },

  async getLedgerTransactions() {
    return request<{ items: any[]; accounts: any[]; source: string }>('/organization/ledger/transactions')
  },

  async addLedgerTransaction(payload: {
    amount: number
    direction?: string
    title?: string
    date?: string
    counterpartyName?: string
    category?: string
  }) {
    return request<{ item: any }>('/organization/ledger/transactions', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
}
