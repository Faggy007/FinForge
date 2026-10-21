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
const overdraftTerm = ref(14)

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
  accounts: [
    {
      id: 'account-rub-001',
      name: 'Основной расчетный счет',
      maskedNumber: '•••• 4821',
      bankName: 'АО «АЛЬФА-БАНК»',
      balance: 2450000,
      currency: 'RUB',
      isPrimary: true
    },
    {
      id: 'account-rub-002',
      name: 'Счет для налоговых резервов',
      maskedNumber: '•••• 9174',
      bankName: 'АО «АЛЬФА-БАНК»',
      balance: 380000,
      currency: 'RUB',
      isPrimary: false
    }
  ]
})

const payments = ref<PaymentItem[]>([
  {
    id: 'pay-1',
    name: 'ООО «СеверСталь»',
    subtitle: 'Счет № 489-С (закупка сырья)',
    date: '28 окт',
    amount: -1240000,
    type: 'expense',
    canSplit: true,
    isSplit: false
  },
  {
    id: 'pay-2',
    name: 'ЕНП (ФНС России)',
    subtitle: 'НДС за 3 квартал + взносы',
    date: '28 окт',
    amount: -420000,
    type: 'expense'
  },
  {
    id: 'pay-3',
    name: 'Пик кассового разрыва',
    subtitle: 'Кассовый разрыв без кредита',
    date: '03 ноя',
    amount: -860000,
    type: 'expense',
    isDeficitPeak: true
  },
  {
    id: 'pay-4',
    name: 'ООО «Вектор-Снаб»',
    subtitle: 'Сдвиг оплаты с 25.10 (+14 дн.)',
    date: '08 ноя',
    amount: 750000,
    type: 'income',
    canFactor: true,
    isFactored: false
  },
  {
    id: 'pay-5',
    name: 'ООО «ДомПроект»',
    subtitle: 'Оплата по договору №128',
    date: '12 ноя',
    amount: 1200000,
    type: 'income'
  }
])

const activeApplication = ref<any>(null)
const feedItems = ref<FeedEvent[]>([])

let hasInitialized = false

async function initDashboardFromApi() {
  if (hasInitialized) return
  hasInitialized = true
  isLoading.value = true

  try {
    const data = await api.getDashboard(currentHorizon.value)
    isBackendConnected.value = true
    if (data.company) companyData.value = { ...companyData.value, ...data.company }
    if (data.balances) balancesData.value = data.balances
    if (data.upcomingEvents && data.upcomingEvents.length > 0) {
      payments.value = data.upcomingEvents.map((e: any) => {
        const isIncome = e.type === 'INCOME' || e.type === 'income'
        let formattedDate = e.date || ''
        if (formattedDate.includes('-')) {
          const parts = formattedDate.split('-')
          if (parts.length === 3) {
            const months = ['', 'янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']
            const m = parseInt(parts[1], 10)
            formattedDate = `${parseInt(parts[2], 10)} ${months[m] || parts[1]}`
          }
        }
        return {
          id: e.id,
          name: e.title || e.name || 'Операция',
          subtitle: e.subtitle || (e.category === 'SUPPLIER' ? 'Закупка сырья' : e.category === 'SALARY' ? 'Регулярная выплата' : e.category === 'TAX' ? 'ЕНП (НДС и взносы)' : 'Договор контрагента'),
          date: formattedDate,
          amount: isIncome ? Math.abs(e.amount) : -Math.abs(e.amount),
          type: isIncome ? 'income' : 'expense',
          canSplit: e.id === 'event-supplier-001' || e.id === 'pay-1' || e.canSplit,
          isSplit: e.isSplit ?? false,
          canFactor: e.id === 'event-income-001' || e.id === 'pay-4' || e.canFactor,
          isFactored: e.isFactored ?? false,
          isDeficitPeak: e.isDeficitPeak || e.id === 'pay-3' || (e.amount === 1240000 && !isIncome)
        }
      })
    }
    if (data.activeApplication) {
      activeApplication.value = data.activeApplication
    }
    if (data.feed && data.feed.length > 0) {
      feedItems.value = data.feed.map((f: any) => {
        const created = f.createdAt ? new Date(f.createdAt) : new Date()
        return {
          id: f.id,
          title: f.title,
          desc: f.description || f.desc || '',
          amount: f.amount || (f.type === 'FORECAST_READY' ? '-860 000 ₽' : undefined),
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
      isBackendConnected.value = true
      const now = new Date()
      lastSyncTime.value = now.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
      hasInitialized = false
      await initDashboardFromApi()
      toast('Данные успешно синхронизированы с сервером Альфа-Банка')
    } catch {
      toast('Ошибка синхронизации с API, проверьте соединение')
    } finally {
      isLoading.value = false
    }
  }

  async function setScenario(scen: Scenario) {
    activeScenario.value = scen
    isOverdraftActive.value = false

    if (scen === 'gap') {
      currentStressLevel.value = -20
      toast('Переключено на сценарий: Кассовый разрыв (-860 000 ₽)')
    } else if (scen === 'growth') {
      activeTab.value = 'solutions'
      toast('Переключено на сценарий: Проект развития (3,5 млн ₽)')
    } else {
      currentStressLevel.value = 0
      toast('Переключено на сценарий: Норма (устойчивость)')
    }

    try {
      await api.getForecast(currentHorizon.value)
      isBackendConnected.value = true
    } catch {}
  }

  async function setHorizon(days: Horizon) {
    currentHorizon.value = days
    toast(`Горизонт прогноза изменён: ${days} дней`)
    try {
      await api.getForecast(days)
      isBackendConnected.value = true
    } catch {}
  }

  async function applyStressLevel(lvl: StressLevel) {
    currentStressLevel.value = lvl
    try {
      await api.getForecast(currentHorizon.value)
      isBackendConnected.value = true
    } catch {}
  }

  async function toggleSplit() {
    isPaymentSplit.value = !isPaymentSplit.value
    const p = payments.value.find(item => item.id === 'event-supplier-001' || item.id === 'pay-1')
    if (p) p.isSplit = isPaymentSplit.value

    toast(isPaymentSplit.value ? 'Платеж разделен 50% на 15.11' : 'Разбивка отменена')

    try {
      const targetId = p?.id || 'event-supplier-001'
      const newAmount = isPaymentSplit.value ? 620000 : 1240000
      await api.updateCashFlowEvent(targetId, { amount: newAmount })
      isBackendConnected.value = true
    } catch {}
  }

  async function toggleFactoring() {
    isFactored.value = !isFactored.value
    const p = payments.value.find(item => item.id === 'event-income-001' || item.id === 'pay-4')
    if (p) p.isFactored = isFactored.value

    toast(isFactored.value ? 'Накладная уступлена факторингу (+750к ₽)' : 'Уступка отменена')

    try {
      const targetId = p?.id || 'event-income-001'
      const newDate = isFactored.value ? '2026-10-28' : '2026-11-08'
      await api.updateCashFlowEvent(targetId, { date: newDate })
      isBackendConnected.value = true
    } catch {}
  }

  async function activateOverdraft() {
    isOverdraftActive.value = true
    toast('Овердрафт «Экспресс» на 860 000 ₽ успешно активирован!')

    try {
      await api.createIntent({
        purpose: 'CASH_GAP',
        requestedAmount: 860000,
        description: 'Овердрафт Экспресс для закрытия кассового разрыва'
      })
      isBackendConnected.value = true
    } catch {}
  }

  async function addPayment(name: string, amount: number, type: 'income' | 'expense', date: string) {
    const formattedDate = date.slice(5)
    payments.value.unshift({
      id: 'custom-' + Date.now(),
      name,
      subtitle: 'Внесено через API',
      date: formattedDate,
      amount: type === 'income' ? Math.abs(amount) : -Math.abs(amount),
      type
    })
    toast(`${type === 'income' ? 'Поступление' : 'Расход'} (${amount.toLocaleString('ru-RU')} ₽) добавлен. Прогноз пересчитан`)

    try {
      await api.addCashFlowEvent({
        title: name,
        amount,
        type,
        date
      })
      isBackendConnected.value = true
    } catch {}
  }

  const currentDeficitSum = computed(() => {
    if (isOverdraftActive.value) return 420000
    let deficit = -860000
    if (isFactored.value) deficit += 560000
    if (isPaymentSplit.value) deficit += 560000
    return deficit
  })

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
    activeApplication,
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
    toast,
    syncWithBackend,
    setScenario,
    setHorizon,
    applyStressLevel,
    toggleSplit,
    toggleFactoring,
    activateOverdraft,
    addPayment
  }
}
