const BASE_URL = '/api'

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const headers = {
    'Content-Type': 'application/json',
    'X-Correlation-Id': '7ab91e41-14ca-4cc8-a3c6-10479f4660fb',
    ...(options.headers || {}),
  }

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(`API Error [${response.status}] ${endpoint}: ${errorText}`)
  }

  return response.json()
}

export interface DashboardData {
  generatedAt: string
  dataFreshness: {
    status: string
    lastSyncAt: string
  }
  company: {
    id: string
    name: string
    inn: string
    kpp?: string
    ogrn?: string
    industry?: any
    businessAgeMonths?: number
    legalStatus?: string
    ceo?: string
    accountNumber?: string
    bankName?: string
  }
  balances: {
    total: number
    currency: string
    monthDelta: number
    accounts: Array<{
      id: string
      name: string
      maskedNumber: string
      bankName?: string
      balance: number
      currency: string
      isPrimary?: boolean
    }>
  }
  cashFlowSummary: {
    potentialIncome: number
    potentialExpense: number
    potentialIncomeCount: number
    mandatoryExpenseCount: number
    currentDeficitSum?: number
  }
  reserve: {
    amount: number
    recommendedAmount: number
    coverageMonths: number
    status: string
  }
  forecast: {
    alarmLevel: string
    horizonDays: number
    minimumBalance: number
    minimumBalanceDate: string
    cashGapAmount?: number
    cashGapDate?: string
    recommendedReserve?: number
    summary: string
    points: Array<{ date: string; balance: number }>
    drivers?: Array<{ eventId: string; date: string; impact: number; title: string }>
    limitations: string[]
  }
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
  }>
  activeApplication: any
  overrides?: {
    isOverdraftActive?: boolean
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
  async getDashboard(forecastDays = 60): Promise<DashboardData> {
    return request<DashboardData>(`/dashboard?forecastDays=${forecastDays}`)
  },

  async syncDashboard(): Promise<{ status?: string; syncedAt?: string; completedAt?: string }> {
    return request('/dashboard/sync', {
      method: 'POST',
    })
  },

  async getForecast(days = 60) {
    return request(`/forecast?days=${days}`)
  },

  async getCashFlowEvents(from?: string, to?: string) {
    const params = new URLSearchParams()
    if (from) params.set('from', from)
    if (to) params.set('to', to)
    const query = params.toString() ? `?${params.toString()}` : ''
    return request<{ items: any[] }>(`/cash-flow/events${query}`)
  },

  async addCashFlowEvent(payload: {
    title: string
    amount: number
    type: string
    date: string
    category?: string
  }) {
    let formattedDate = payload.date
    if (!formattedDate.includes('-')) {
      formattedDate = `2026-11-${payload.date.slice(0, 2).padStart(2, '0')}`
    } else if (formattedDate.length === 5) {
      formattedDate = `2026-${formattedDate}`
    }

    return request('/cash-flow/events', {
      method: 'POST',
      body: JSON.stringify({
        title: payload.title,
        amount: Math.abs(payload.amount),
        type: payload.type.toUpperCase(),
        date: formattedDate,
        category: payload.category || (payload.type.toLowerCase() === 'income' ? 'OTHER' : 'SUPPLIER'),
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

  async createApplication(payload: Record<string, any>) {
    return request('/financing/intents', {
      method: 'POST',
      body: JSON.stringify({
        purpose: payload.purpose || 'CASH_GAP',
        requestedAmount: payload.amount || 860000,
        description: payload.productName || 'Заявка на финансирование',
      }),
    })
  },

  async getActiveApplication() {
    return request('/credit-applications/active')
  },

  async getFeed(limit = 10) {
    return request(`/feed?limit=${limit}`)
  },

  async checkHealth(): Promise<boolean> {
    try {
      const res = await fetch('/health')
      return res.ok
    } catch {
      return false
    }
  },
}
