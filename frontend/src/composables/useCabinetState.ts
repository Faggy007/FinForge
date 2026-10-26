import { ref, computed } from 'vue'
import type {
  Tab,
  Scenario,
  Horizon,
  StressLevel,
  PaymentItem,
  FeedEvent,
  CompanyData,
  BalancesData,
  CashFlowSummary,
  ReserveData,
  ForecastData,
} from '../types'
import { api, type DashboardData } from '../api'
import {
  formatMoney,
  formatSignedMoney,
  formatMoneyExact,
  formatCompactMoney,
  formatEventDate,
  formatDateTime,
  maskAccountNumber,
} from '../utils/formatters'
import { analytics } from '../utils/analytics'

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
let toastTimer: ReturnType<typeof setTimeout> | null = null

const showExpressModal = ref(false)
const showAdjustModal = ref(false)
const showEventDialog = ref(false)

const overdraftAmount = ref(860000)
const overdraftTerm = ref(30)

const companyData = ref<CompanyData>({
  id: 'org-1842',
  name: 'ООО «Северная чашка»',
  inn: '5401234567',
  kpp: '540101001',
  ogrn: '1235400000001',
  industry: 'Деятельность ресторанов и кафе',
  businessAgeMonths: 55,
  legalStatus: 'ACTIVE',
  ceo: 'Соколов Алексей Сергеевич',
  accountNumber: '40702810900000004821',
  accountMasked: '•••• 4821',
  bankName: 'АО «АЛЬФА-БАНК»',
})

const balancesData = ref<BalancesData>({
  total: 2830000,
  currency: 'RUB',
  monthDelta: 420000,
  accounts: [],
})

const cashFlowSummary = ref<CashFlowSummary>({
  potentialIncome: 0,
  potentialExpense: 0,
  potentialIncomeCount: 0,
  mandatoryExpenseCount: 0,
  currentDeficitSum: -860000,
})

const reserveData = ref<ReserveData>({
  amount: 0,
  recommendedAmount: 300000,
  coverageMonths: 0,
  status: 'BELOW_RECOMMENDED',
})

const forecastData = ref<ForecastData>({
  alarmLevel: 'CRITICAL_DEFICIT',
  horizonDays: 60,
  minimumBalance: -860000,
  minimumBalanceDate: '2026-10-28',
  cashGapAmount: -860000,
  cashGapDate: '2026-10-28',
  recommendedReserve: 300000,
  summary: '',
  points: [],
  drivers: [],
  limitations: [],
})

const cashFlowHistory = ref<
  Array<{ month: string; income: number; expense: number; netCashFlow: number }>
>([])

const payments = ref<PaymentItem[]>([])
const calendarOperations = ref<PaymentItem[]>([])

const activeApplication = ref<any>(null)
const currentApplicationId = ref<string | null>(null)
const adjustingEventId = ref<string | null>('event-income-001')
const feedItems = ref<FeedEvent[]>([])

let hasInitialized = false

function mapUpcomingEvents(events: DashboardData['upcomingEvents'] | DashboardData['calendarOperations']): PaymentItem[] {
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
      canSplit: Boolean(e.canSplit ?? (e.category === 'SUPPLIER' || e.id === 'event-supplier-001')),
      isSplit: Boolean(e.id === 'event-supplier-001' ? e.date === '2026-11-15' : e.isSplit),
      canFactor: Boolean(e.canFactor ?? (isIncome || e.id === 'event-income-001')),
      isFactored: Boolean(e.id === 'event-income-001' ? e.date === '2026-10-27' : e.isFactored),
      isDeficitPeak: Boolean(e.isDeficitPeak),
      kind: e.kind || (e.financialLayer === 'FACT' ? 'bank' : e.isDeficitPeak ? 'forecast' : 'potential'),
      source: e.source || '',
      accountId: e.accountId,
      accountNumber: e.accountNumber,
      transactionId: e.transactionId,
      matchStatus: e.matchStatus || '',
      paymentStatus: e.paymentStatus || '',
      paymentStatusLabel: e.paymentStatusLabel || '',
    }
  })
}

const LIQUIDITY_PRODUCTS = new Set(['OVERDRAFT', 'REVOLVING_CREDIT_LINE'])

function isLiquidityProduct(app: { productCode?: string; offer?: { productCode?: string } } | null | undefined) {
  if (!app) return false
  const code = app.productCode || app.offer?.productCode
  return Boolean(code && LIQUIDITY_PRODUCTS.has(String(code)))
}

const backendGapResolved = ref(false)

const DEMO_ACCOUNT_FULL = '40702810900000004821'

function applyDashboardPayload(data: DashboardData) {
  if (data.company) {
    const primary = data.balances?.accounts?.find((a) => a.isPrimary) || data.balances?.accounts?.[0]
    const rawFromCompany = data.company.accountNumber || ''
    const rawFromAccount = String((primary as { accountNumber?: string } | undefined)?.accountNumber || '')
    const fullNumber = [rawFromAccount, rawFromCompany].find((v) => v && !v.includes('•')) || DEMO_ACCOUNT_FULL
    const masked =
      data.company.accountMasked ||
      primary?.maskedNumber ||
      maskAccountNumber(fullNumber)
    companyData.value = {
      ...companyData.value,
      ...data.company,
      accountNumber: fullNumber,
      accountMasked: masked,
    }
  }
  if (data.balances) balancesData.value = data.balances
  if (data.cashFlowSummary) cashFlowSummary.value = data.cashFlowSummary
  if (data.reserve) reserveData.value = data.reserve
  if (data.forecast) {
    forecastData.value = {
      ...forecastData.value,
      ...data.forecast,
      points: data.forecast.points || [],
    }
    const gap = data.forecast.cashGapAmount ?? data.forecast.minimumBalance
    if (typeof gap === 'number' && gap < 0) {
      overdraftAmount.value = Math.abs(gap)
    }
  }
  if (data.cashFlowHistory) cashFlowHistory.value = data.cashFlowHistory
  if (data.upcomingEvents) payments.value = mapUpcomingEvents(data.upcomingEvents)
  if (data.calendarOperations) calendarOperations.value = mapUpcomingEvents(data.calendarOperations)
  const supplierEvent = (data.upcomingEvents || []).find(
    (e: any) => e.id === 'event-supplier-001' || e.category === 'SUPPLIER'
  )
  const incomeEvent = (data.upcomingEvents || []).find(
    (e: any) => e.id === 'event-income-001' || e.type === 'INCOME' || e.type === 'income'
  )
  if (incomeEvent && incomeEvent.date === '2026-10-27') {
    isFactored.value = true
    isPaymentSplit.value = false
  } else if (supplierEvent && supplierEvent.date === '2026-11-15') {
    isPaymentSplit.value = true
    isFactored.value = false
  } else {
    isPaymentSplit.value = false
    isFactored.value = false
  }
  if (data.activeApplication !== undefined) {
    activeApplication.value = data.activeApplication
    currentApplicationId.value = data.activeApplication?.id ?? null
  }
  isOverdraftActive.value = Boolean(
    data.overrides?.isOverdraftActive ||
      (isLiquidityProduct(data.activeApplication) &&
        (data.activeApplication?.issued || data.activeApplication?.status === 'ISSUED'))
  )
  backendGapResolved.value = Boolean(data.overrides?.gapResolved)
  if (Array.isArray(data.feed)) {
    feedItems.value = data.feed.map((f: any) => {
      const { dateText, timeText } = formatDateTime(f.createdAt)
      return {
        id: f.id,
        title: f.title,
        desc: f.description || f.desc || '',
        amount: f.amount ? formatMoney(f.amount) : undefined,
        dateText,
        timeText,
        type: f.type || '',
        requiresAction: Boolean(f.requiresAction ?? f.requires_action),
        categories: f.categories || [f.type || 'Событие'],
      }
    })
  }
  if (data.dataFreshness?.lastSyncAt) {
    const { timeText } = formatDateTime(data.dataFreshness.lastSyncAt)
    lastSyncTime.value = timeText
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
    points: data.points || [],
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

      analytics.track('scenario_switched', { scenario: scen })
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
      await new Promise((resolve) => setTimeout(resolve, 250))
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
    analytics.track('horizon_changed', { days })
    toast(`Горизонт прогноза изменён: ${days} дней`)
    try {
      await refreshDashboard()
    } catch (err) {
      console.error(err)
      toast('Не удалось пересчитать прогноз на выбранный горизонт')
    }
  }

  async function applyStressLevel(lvl: StressLevel) {
    currentStressLevel.value = lvl
    analytics.track('stress_level_adjusted', { stressPercent: lvl })
    try {
      await refreshForecastOnly()
    } catch (err) {
      console.error(err)
      toast('Не удалось применить стресс-сценарий')
    }
  }

  async function toggleSplit() {
    const next = !isPaymentSplit.value
    const wasFactored = isFactored.value
    isPaymentSplit.value = next
    if (next) isFactored.value = false
    const p = payments.value.find((item) => item.canSplit || item.category === 'SUPPLIER' || item.id === 'event-supplier-001')
    if (p) p.isSplit = next

    analytics.track('split_payment_toggled', { active: next })
    toast(next ? 'Платёж поставщику перенесён на 15.11 — переплата 0 ₽' : 'Перенос платежа отменён')

    try {
      if (wasFactored) {
        const income = payments.value.find((item) => item.canFactor || item.type === 'income' || item.id === 'event-income-001')
        if (income) {
          income.isFactored = false
          await api.updateCashFlowEvent(income.id || 'event-income-001', { date: '2026-11-08' })
        }
      }
      const targetId = p?.id || 'event-supplier-001'
      const updates: Record<string, any> = {
        date: next ? '2026-11-15' : '2026-10-28',
      }
      if (p?.amount) {
        updates.amount = Math.abs(p.amount)
      }
      await api.updateCashFlowEvent(targetId, updates)
      await refreshDashboard()
    } catch (err) {
      console.error(err)
      toast('Не удалось обновить дату платежа поставщику')
    }
  }

  async function toggleFactoring() {
    const next = !isFactored.value
    isFactored.value = next
    if (next) isPaymentSplit.value = false
    const p = payments.value.find((item) => item.canFactor || item.type === 'income' || item.id === 'event-income-001')
    if (p) p.isFactored = next
    const supplier = payments.value.find((item) => item.canSplit || item.category === 'SUPPLIER' || item.id === 'event-supplier-001')

    analytics.track('factoring_toggled', { active: next })
    toast(
      next
        ? 'Факторинг ~12 000 ₽: 750к ₽ до пика, поставщик перенесён'
        : 'Уступка факторингу отменена'
    )

    try {
      const incomeId = p?.id || 'event-income-001'
      const incomeUpdates: Record<string, any> = {
        date: next ? '2026-10-27' : '2026-11-08',
      }
      if (p?.amount) {
        incomeUpdates.amount = Math.abs(p.amount)
      }
      await api.updateCashFlowEvent(incomeId, incomeUpdates)

      const supplierId = supplier?.id || 'event-supplier-001'
      const supplierUpdates: Record<string, any> = {
        date: next ? '2026-11-15' : '2026-10-28',
      }
      if (supplier?.amount) {
        supplierUpdates.amount = Math.abs(supplier.amount)
      }
      await api.updateCashFlowEvent(supplierId, supplierUpdates)
      await refreshDashboard()
    } catch (err) {
      console.error(err)
      toast('Не удалось обновить факторинговые операции')
    }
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
      description: 'Покрытие кассового разрыва',
    })
    const applicationId = draft.applicationId || draft.application?.applicationId
    analytics.track('application_draft_created', { product: 'OVERDRAFT', amount: overdraftAmount.value, applicationId })
    currentApplicationId.value = applicationId
    activeApplication.value = draft.application || { id: applicationId, status: 'DRAFT' }
    return applicationId as string
  }

  async function restartExpressConveyor() {
    isOverdraftActive.value = false
    activeApplication.value = null
    currentApplicationId.value = null

    const result: any = await api.restartExpressSimulation({
      amount: overdraftAmount.value,
      termDays: overdraftTerm.value,
      termMonths: 1,
      productCode: 'OVERDRAFT',
    })
    const app = result.application || result
    const applicationId = result.applicationId || app?.applicationId || app?.id
    currentApplicationId.value = applicationId
    activeApplication.value = {
      id: applicationId,
      status: app.status,
      productName: app.productName,
      productCode: app.productCode,
      requestedAmount: app.requestedAmount ?? app.amount,
      termDays: app.termDays,
      termMonths: app.termMonths,
      score: app.scoring?.score,
      scoring: app.scoring,
      decision: app.decision,
      offer: app.offer,
      signed: app.signed,
      issued: app.issued,
    }
    await refreshDashboard()
    return result
  }

  async function startGrowthApplication() {
    const draft = await api.createApplication({
      productName: 'Кредит на развитие бизнеса',
      productType: 'BUSINESS_GROWTH',
      productCode: 'BUSINESS_GROWTH',
      amount: 3500000,
      termMonths: 24,
      purpose: 'EQUIPMENT',
      source: 'CATALOG',
      description: 'Приобретение 4-осевого ЧПУ-станка',
    })
    const applicationId = draft.applicationId || draft.application?.applicationId
    analytics.track('application_draft_created', { product: 'BUSINESS_GROWTH', amount: 3500000, applicationId })
    currentApplicationId.value = applicationId
    activeApplication.value = draft.application || { id: applicationId, status: 'DRAFT' }
    return applicationId as string
  }

  async function submitCurrentApplication() {
    const id = currentApplicationId.value || activeApplication.value?.id
    if (!id) throw new Error('Заявка не найдена')
    await api.acceptConsent(id)
    const result: any = await api.submitApplication(id)
    analytics.track('application_submitted', { applicationId: id, status: result?.status })
    activeApplication.value = result.application || result
    currentApplicationId.value = result.applicationId || id
    return result
  }

  async function signCurrentApplication() {
    const remote = await api.getActiveApplication()
    const appRemote = remote?.application || remote
    if (appRemote?.id) {
      currentApplicationId.value = appRemote.id
      activeApplication.value = appRemote
    }
    const applicationId = currentApplicationId.value || appRemote?.id
    if (!applicationId) {
      throw new Error('Нет активной заявки для подписания. Запустите конвейер заново.')
    }
    const status = String(appRemote?.status || activeApplication.value?.status || '')
    if (status === 'ISSUED') {
      isOverdraftActive.value = isLiquidityProduct(appRemote || activeApplication.value)
      await refreshDashboard()
      return { applicationId, status: 'ISSUED', application: appRemote || activeApplication.value }
    }
    if (!['APPROVED', 'APPROVED_WITH_CHANGES'].includes(status)) {
      throw new Error(
        status
          ? `Подписание недоступно: статус заявки «${status}». Дождитесь одобрения банка.`
          : 'Подписание доступно только после одобрения заявки.'
      )
    }
    const result: any = await api.signApplication(applicationId)
    analytics.track('application_signed_sms', { applicationId })
    activeApplication.value = result.application || result
    currentApplicationId.value = result.applicationId || applicationId
    const app = result.application || result
    isOverdraftActive.value = isLiquidityProduct(app) || Boolean(app?.productCode == null && app?.status === 'ISSUED')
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
        else if (isLiquidityProduct(app)) isOverdraftActive.value = true
      } else {
        await submitCurrentApplication()
        await signCurrentApplication()
      }
      toast('Овердрафт «Экспресс» активирован, лимит доступен')
    } catch (err) {
      console.warn(err)
      toast('Не удалось активировать овердрафт — проверьте моки и заявку')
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
      flexibility: payload.requirement === 'MANDATORY' ? 'FIXED' : 'MOVABLE',
    })
    showAdjustModal.value = false
    await refreshDashboard()
    toast('Событие обновлено, прогноз пересчитан')
  }

  async function exportCalendarExcel() {
    try {
      await api.downloadPaymentRegisterExcel()
      toast('Реестр выгружен в Excel из БД')
    } catch (err) {
      toast(err instanceof Error ? err.message : 'Не удалось выгрузить Excel')
    }
  }

  async function addPayment(
    name: string,
    amount: number,
    type: 'income' | 'expense',
    date: string,
    flexibility?: string,
    requirement?: string
  ) {
    isLoading.value = true
    try {
      await api.addCashFlowEvent({
        title: name,
        amount,
        type,
        date,
        flexibility,
        requirement,
      })
      await refreshDashboard()
      toast(`${type === 'income' ? 'Поступление' : 'Расход'} (${formatMoney(amount)}) добавлен. Прогноз пересчитан`)
    } catch (err) {
      console.error(err)
      toast('Не удалось сохранить операцию на сервере')
    } finally {
      isLoading.value = false
    }
  }

  const currentDeficitSum = computed(() => {
    if (isOverdraftActive.value) {
      return Number(forecastData.value.minimumBalance ?? 0)
    }
    const fromApi = cashFlowSummary.value.currentDeficitSum ?? forecastData.value.cashGapAmount
    if (fromApi != null) return Number(fromApi)
    return -860000
  })

  /** Единая маска р/с для радара / ленты / модалок (P2). */
  const primaryAccountMasked = computed(() => {
    const fromBalances =
      balancesData.value.accounts?.find((a) => a.isPrimary)?.maskedNumber ||
      balancesData.value.accounts?.[0]?.maskedNumber
    return (
      fromBalances ||
      companyData.value.accountMasked ||
      maskAccountNumber(companyData.value.accountNumber) ||
      '•••• 4821'
    )
  })

  const primaryAccountShort = computed(() =>
    primaryAccountMasked.value.replace('•••• ', '•')
  )

  return {
    activeTab,
    activeScenario,
    currentHorizon,
    currentStressLevel,
    isOverdraftActive,
    backendGapResolved,
    primaryAccountMasked,
    primaryAccountShort,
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
    calendarOperations,
    currentDeficitSum,
    formatMoney,
    formatSignedMoney,
    formatMoneyExact,
    formatCompactMoney,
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
    restartExpressConveyor,
    startGrowthApplication,
    submitCurrentApplication,
    signCurrentApplication,
    openAdjustModal,
    saveAdjustedEvent,
    exportCalendarExcel,
    addPayment,
    refreshDashboard,
  }
}
