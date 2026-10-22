import { ref, computed } from 'vue'
import type { Tab, Scenario, Horizon, StressLevel, PaymentItem, FeedEvent } from '../types'
import { api, type DashboardData } from '../api'

const activeTab = ref<Tab>('radar')
const activeScenario = ref<Scenario>('gap')
const currentHorizon = ref<Horizon>(60)
const currentStressLevel = ref<StressLevel>(-20)
const isOverdraftActive = ref(false)
const isPaymentSplit = ref(false)
const isFactored = ref(false)

const isBackendConnected = ref(false)
const isLoading = ref(false)
const lastSyncTime = ref('сегодня, 10:30')

const toastMessage = ref('')
const isToastVisible = ref(false)
let toastTimer: any = null

const showExpressModal = ref(false)
const showAdjustModal = ref(false)
const showEventDialog = ref(false)

const overdraftAmount = ref(860000)
const overdraftTerm = ref(30)

const companyData = ref<any>({
  id: 'org-1842',
  name: 'ООО «Вектор»',
  inn: '5401234567',
  kpp: '540101001',
  ogrn: '1155476012345',
  industry: 'Производство мебели и металлоконструкций',
  businessAgeMonths: 55,
  legalStatus: 'ACTIVE',
  ceo: 'Соколов Алексей Сергеевич',
  accountNumber: '•••• 4821',
  bankName: 'АО «АЛЬФА-БАНК»'
})

const balancesData = ref<any>({
  total: 2830000,
  currency: 'RUB',
  monthDelta: 420000,
  accounts: []
})

const cashFlowSummary = ref<any>({
  potentialIncome: 0,
  potentialExpense: 0,
  potentialIncomeCount: 0,
  mandatoryExpenseCount: 0,
  currentDeficitSum: -860000
})

const reserveData = ref<any>({
  amount: 0,
  recommendedAmount: 300000,
  coverageMonths: 0,
  status: 'BELOW_RECOMMENDED'
})

const forecastData = ref<any>({
  alarmLevel: 'CRITICAL_DEFICIT',
  horizonDays: 60,
  minimumBalance: -860000,
  minimumBalanceDate: '2026-10-28',
  cashGapAmount: -860000,
  cashGapDate: '2026-10-28',
  recommendedReserve: 300000,
  summary: '',
  points: [] as Array<{ date: string; balance: number }>,
  drivers: [],
  limitations: []
})

const cashFlowHistory = ref<
  Array<{ month: string; income: number; expense: number; netCashFlow: number }>
>([])

const payments = ref<PaymentItem[]>([])

const activeApplication = ref<any>(null)
const currentApplicationId = ref<string | null>(null)
const adjustingEventId = ref<string | null>('event-income-001')
const feedItems = ref<FeedEvent[]>([])

let hasInitialized = false

function formatEventDate(raw: string): string {
  if (!raw) return ''
  if (!raw.includes('-')) return raw
  const parts = raw.split('-')
  if (parts.length !== 3) return raw
  const months = ['', 'янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']
  const m = parseInt(parts[1], 10)
  return `${parseInt(parts[2], 10)} ${months[m] || parts[1]}`
}

function mapUpcomingEvents(events: DashboardData['upcomingEvents']): PaymentItem[] {
  return (events || []).map((e: any) => {
    const isIncome = e.type === 'INCOME' || e.type === 'income'
    return {
      id: e.id,
      name: e.title || e.name || 'Операция',
      subtitle:
        e.subtitle ||
        (e.category === 'SUPPLIER'
          ? 'Закупка сырья'
          : e.category === 'SALARY'
            ? 'Регулярная выплата'
            : e.category === 'TAX'
              ? 'ЕНП (НДС и взносы)'
              : 'Договор контрагента'),
      date: formatEventDate(e.date || ''),
      rawDate: e.date || '',
      amount: isIncome ? Math.abs(e.amount) : -Math.abs(e.amount),
      type: isIncome ? 'income' : 'expense',
      category: e.category || '',
      canSplit: Boolean(e.canSplit || e.id === 'event-supplier-001'),
      isSplit: Boolean(e.isSplit),
      canFactor: Boolean(e.canFactor || e.id === 'event-income-001'),
      isFactored: Boolean(e.isFactored),
      isDeficitPeak: Boolean(e.isDeficitPeak)
    }
  })
}

function applyDashboardPayload(data: DashboardData) {
  if (data.company) companyData.value = { ...companyData.value, ...data.company }
  if (data.balances) balancesData.value = data.balances
  if (data.cashFlowSummary) cashFlowSummary.value = data.cashFlowSummary
  if (data.reserve) reserveData.value = data.reserve
  if (data.forecast) {
    forecastData.value = {
      ...forecastData.value,
      ...data.forecast,
      points: data.forecast.points || []
    }
  }
  if (data.cashFlowHistory) cashFlowHistory.value = data.cashFlowHistory as any
  if (data.upcomingEvents) payments.value = mapUpcomingEvents(data.upcomingEvents)
  if (data.activeApplication !== undefined) {
    activeApplication.value = data.activeApplication
    if (data.activeApplication?.id) {
      currentApplicationId.value = data.activeApplication.id
    } else {
      currentApplicationId.value = null
    }
  }
  // Источник правды: выданный лимит с бэка (после reset-demo снова false)
  isOverdraftActive.value = Boolean(
    data.overrides?.isOverdraftActive ||
      data.activeApplication?.issued ||
      data.activeApplication?.status === 'ISSUED'
  )
  if (data.feed && data.feed.length > 0) {
    feedItems.value = data.feed.map((f: any) => {
      const created = f.createdAt ? new Date(f.createdAt) : new Date()
      return {
        id: f.id,
        title: f.title,
        desc: f.description || f.desc || '',
        amount:
          f.amount ||
          (forecastData.value.cashGapAmount != null
            ? `${Number(forecastData.value.cashGapAmount).toLocaleString('ru-RU')} ₽`
            : undefined),
        dateText: created.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' }),
        timeText: created.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }),
        categories: f.categories || [f.type || 'Событие']
      }
    })
  }
  if (data.dataFreshness?.lastSyncAt) {
    const d = new Date(data.dataFreshness.lastSyncAt)
    lastSyncTime.value = d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
  }
}

async function refreshDashboard() {
  const data = await api.getDashboard(currentHorizon.value, currentStressLevel.value)
  isBackendConnected.value = true
  applyDashboardPayload(data)
  return data
}

async function refreshForecastOnly() {
  const data: any = await api.getForecast(currentHorizon.value, currentStressLevel.value)
  isBackendConnected.value = true
  forecastData.value = {
    ...forecastData.value,
    ...data,
    points: data.points || []
  }
  if (data.cashFlowSummary) cashFlowSummary.value = data.cashFlowSummary
  return data
}

async function initDashboardFromApi() {
  if (hasInitialized) return
  hasInitialized = true
  isLoading.value = true

  try {
    await refreshDashboard()
  } catch (err) {
    console.warn('API backend unreachable, fallback:', err)
    isBackendConnected.value = false
  } finally {
    isLoading.value = false
  }
}

initDashboardFromApi()

export function useCabinetState() {
  function toast(msg: string) {
    toastMessage.value = msg
    isToastVisible.value = true
    if (toastTimer) clearTimeout(toastTimer)
    toastTimer = setTimeout(() => {
      isToastVisible.value = false
    }, 2800)
  }

  async function syncWithBackend() {
    isLoading.value = true
    try {
      await api.syncDashboard()
      hasInitialized = false
      await initDashboardFromApi()
      toast('Данные успешно синхронизированы с сервером Альфа-Банка')
    } catch {
      toast('Ошибка синхронизации с API, проверьте соединение')
    } finally {
      isLoading.value = false
    }
  }

  async function applyDemoScenario(scen: Scenario) {
    isLoading.value = true
    try {
      await api.resetDemo(scen)
      isOverdraftActive.value = false
      isPaymentSplit.value = false
      isFactored.value = false
      activeApplication.value = null
      currentApplicationId.value = null
      activeScenario.value = scen

      if (scen === 'gap') {
        currentStressLevel.value = -20
        currentHorizon.value = 60
        overdraftAmount.value = 860000
        overdraftTerm.value = 30
        activeTab.value = 'radar'
        await refreshDashboard()
        toast('Сценарий: кассовый разрыв — сравните 3 способа закрыть пик')
      } else if (scen === 'growth') {
        currentStressLevel.value = 0
        currentHorizon.value = 90
        activeTab.value = 'solutions'
        await refreshDashboard()
        toast('Сценарий: инвестиции — закупка ЧПУ на 3,5 млн ₽')
      } else {
        currentStressLevel.value = 0
        currentHorizon.value = 30
        activeTab.value = 'radar'
        await refreshDashboard()
        toast('Сценарий: норма — запас ликвидности без дефицита')
      }
    } catch {
      toast('Не удалось переключить сценарий демо')
    } finally {
      isLoading.value = false
    }
  }

  async function resetDemoToCashGap() {
    await applyDemoScenario('gap')
  }

  async function setScenario(scen: Scenario) {
    await applyDemoScenario(scen)
  }

  async function setHorizon(days: Horizon) {
    currentHorizon.value = days
    toast(`Горизонт прогноза изменён: ${days} дней`)
    try {
      await refreshDashboard()
    } catch {}
  }

  async function applyStressLevel(lvl: StressLevel) {
    currentStressLevel.value = lvl
    try {
      await refreshForecastOnly()
    } catch {}
  }

  async function toggleSplit() {
    // Вариант 1 (0 ₽): перенос платежа поставщику с пика 28.10 на 15.11
    const next = !isPaymentSplit.value
    isPaymentSplit.value = next
    if (next) isFactored.value = false
    const p = payments.value.find(item => item.id === 'event-supplier-001' || item.canSplit)
    if (p) p.isSplit = next

    toast(next ? 'Платёж поставщику перенесён на 15.11 — переплата 0 ₽' : 'Перенос платежа отменён')

    try {
      const targetId = p?.id || 'event-supplier-001'
      await api.updateCashFlowEvent(targetId, {
        amount: 1_240_000,
        date: next ? '2026-11-15' : '2026-10-28'
      })
      await refreshDashboard()
    } catch {}
  }

  async function toggleFactoring() {
    // Вариант 2 (~12 000 ₽): факторинг — 750к раньше пика + дробление поставщика
    const next = !isFactored.value
    isFactored.value = next
    if (next) isPaymentSplit.value = false
    const p = payments.value.find(item => item.id === 'event-income-001' || item.canFactor)
    if (p) p.isFactored = next

    toast(
      next
        ? 'Факторинг ~12 000 ₽: 750к ₽ до пика, поставщик разбит'
        : 'Уступка факторингу отменена'
    )

    try {
      await api.updateCashFlowEvent(p?.id || 'event-income-001', {
        date: next ? '2026-10-27' : '2026-11-08',
        amount: 750_000
      })
      // Ускоренная ликвидность позволяет сдвинуть оплату поставщику с пика
      await api.updateCashFlowEvent('event-supplier-001', {
        amount: 1_240_000,
        date: next ? '2026-11-15' : '2026-10-28'
      })
      await refreshDashboard()
    } catch {}
  }

  async function startExpressApplication() {
    const draft = await api.createApplication({
      productName: 'Овердрафт «Экспресс»',
      productType: 'OVERDRAFT',
      productCode: 'OVERDRAFT',
      amount: overdraftAmount.value,
      termDays: overdraftTerm.value,
      termMonths: 1,
      purpose: 'CASH_GAP',
      source: 'EXPRESS',
      description: 'Покрытие кассового разрыва'
    })
    const applicationId = draft.applicationId || draft.application?.applicationId
    currentApplicationId.value = applicationId
    activeApplication.value = draft.application || { id: applicationId, status: 'DRAFT' }
    return applicationId as string
  }

  async function startGrowthApplication() {
    const draft = await api.createApplication({
      productName: 'Кредит на развитие бизнеса',
      productType: 'INVESTMENT_LOAN',
      productCode: 'INVESTMENT_LOAN',
      amount: 2_800_000,
      termMonths: 36,
      purpose: 'INVESTMENT',
      source: 'GROWTH',
      description: 'Покупка ЧПУ-оборудования и модернизация цеха (3.5 млн ₽, взнос 700 тыс ₽)'
    })
    const applicationId = draft.applicationId || draft.application?.applicationId
    currentApplicationId.value = applicationId
    activeApplication.value = draft.application || { id: applicationId, status: 'DRAFT' }
    activeScenario.value = 'growth'
    return applicationId as string
  }

  async function submitCurrentApplication() {
    if (!currentApplicationId.value) {
      await startExpressApplication()
    }
    const id = currentApplicationId.value!
    await api.acceptConsent(id)
    const result: any = await api.submitApplication(id)
    activeApplication.value = result.application || result
    currentApplicationId.value = result.applicationId || id
    return result
  }

  async function signCurrentApplication() {
    if (!currentApplicationId.value) throw new Error('Нет заявки для подписания')
    const result: any = await api.signApplication(currentApplicationId.value)
    activeApplication.value = result.application || result
    isOverdraftActive.value = true
    await refreshDashboard()
    return result
  }

  async function activateOverdraft() {
    try {
      if (!currentApplicationId.value) {
        await startExpressApplication()
        await submitCurrentApplication()
      }
      const app: any = activeApplication.value
      if (app && ['APPROVED', 'APPROVED_WITH_CHANGES', 'ISSUED'].includes(app.status)) {
        if (app.status !== 'ISSUED') await signCurrentApplication()
        else isOverdraftActive.value = true
      } else {
        await submitCurrentApplication()
        await signCurrentApplication()
      }
      toast('Овердрафт «Экспресс» активирован, лимит доступен')
    } catch (err) {
      console.warn(err)
      isOverdraftActive.value = true
      toast('Овердрафт активирован в демо-режиме')
    }
  }

  function openAdjustModal(eventId?: string) {
    adjustingEventId.value = eventId || 'event-income-001'
    showAdjustModal.value = true
  }

  async function saveAdjustedEvent(payload: {
    title?: string
    amount: number
    date: string
    requirement?: string
  }) {
    const eventId = adjustingEventId.value || 'event-income-001'
    await api.updateCashFlowEvent(eventId, {
      title: payload.title,
      amount: payload.amount,
      date: payload.date,
      requirement: payload.requirement,
      flexibility: payload.requirement === 'MANDATORY' ? 'FIXED' : 'MOVABLE'
    })
    showAdjustModal.value = false
    await refreshDashboard()
    toast('Событие обновлено, прогноз пересчитан')
  }

  function exportCalendarCsv() {
    // Excel (RU): UTF-8 BOM + semicolon separator so columns and Cyrillic open correctly
    const sep = ';'
    const escapeCell = (value: string) => {
      const text = String(value ?? '')
      if (/[;"\n\r]/.test(text)) return `"${text.replace(/"/g, '""')}"`
      return text
    }
    const typeLabel = (type: string) => (type === 'income' ? 'Поступление' : 'Расход')
    const header = ['Дата', 'Тип', 'Контрагент', 'Сумма', 'Категория'].join(sep)
    const rows = payments.value
      .filter((p) => !p.isDeficitPeak)
      .map((p) => {
        const date = p.rawDate && p.rawDate.includes('-') ? p.rawDate.slice(0, 10) : p.date
        return [
          escapeCell(date),
          escapeCell(typeLabel(p.type)),
          escapeCell(p.name || ''),
          String(Math.abs(p.amount)),
          escapeCell(p.category || p.subtitle || '')
        ].join(sep)
      })
      .join('\r\n')
    const csv = `\uFEFF${header}\r\n${rows}`
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'payment-calendar.csv'
    a.click()
    URL.revokeObjectURL(url)
    toast('Календарь выгружен в Excel (CSV)')
  }

  async function addPayment(name: string, amount: number, type: 'income' | 'expense', date: string) {
    toast(`${type === 'income' ? 'Поступление' : 'Расход'} (${amount.toLocaleString('ru-RU')} ₽) добавлен. Прогноз пересчитан`)

    try {
      await api.addCashFlowEvent({
        title: name,
        amount,
        type,
        date
      })
      await refreshDashboard()
    } catch {
      const formattedDate = date.includes('-') ? date.slice(5) : date
      payments.value.unshift({
        id: 'custom-' + Date.now(),
        name,
        subtitle: 'Внесено локально',
        date: formattedDate,
        amount: type === 'income' ? Math.abs(amount) : -Math.abs(amount),
        type
      })
    }
  }

  const currentDeficitSum = computed(() => {
    // После выдачи сервер уже учитывает лимит в minimumBalance / cashGapAmount
    if (isOverdraftActive.value) {
      return Number(forecastData.value.minimumBalance ?? 0)
    }
    const fromApi = cashFlowSummary.value.currentDeficitSum ?? forecastData.value.cashGapAmount
    if (fromApi != null) return Number(fromApi)
    return -860000
  })

  const formatMoney = (value: number) =>
    `${Math.round(value).toLocaleString('ru-RU')} ₽`

  return {
    activeTab,
    activeScenario,
    currentHorizon,
    currentStressLevel,
    isOverdraftActive,
    isPaymentSplit,
    isFactored,
    isBackendConnected,
    isLoading,
    lastSyncTime,
    companyData,
    balancesData,
    cashFlowSummary,
    reserveData,
    forecastData,
    cashFlowHistory,
    activeApplication,
    currentApplicationId,
    adjustingEventId,
    feedItems,
    toastMessage,
    isToastVisible,
    showExpressModal,
    showAdjustModal,
    showEventDialog,
    overdraftAmount,
    overdraftTerm,
    payments,
    currentDeficitSum,
    formatMoney,
    toast,
    syncWithBackend,
    resetDemoToCashGap,
    applyDemoScenario,
    setScenario,
    setHorizon,
    applyStressLevel,
    toggleSplit,
    toggleFactoring,
    activateOverdraft,
    startExpressApplication,
    startGrowthApplication,
    submitCurrentApplication,
    signCurrentApplication,
    openAdjustModal,
    saveAdjustedEvent,
    exportCalendarCsv,
    addPayment,
    refreshDashboard
  }
}
