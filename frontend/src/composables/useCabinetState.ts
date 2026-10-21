import { ref, computed } from 'vue'
import type { Tab, Scenario, Horizon, StressLevel, PaymentItem, FeedEvent } from '../types'

const activeTab = ref<Tab>('radar')
const activeScenario = ref<Scenario>('gap')
const currentHorizon = ref<Horizon>(60)
const currentStressLevel = ref<StressLevel>(-20)
const isOverdraftActive = ref(false)
const isPaymentSplit = ref(false)
const isFactored = ref(false)

const toastMessage = ref('')
const isToastVisible = ref(false)
let toastTimer: any = null

const showExpressModal = ref(false)
const showAdjustModal = ref(false)
const showEventDialog = ref(false)

const overdraftAmount = ref(860000)
const overdraftTerm = ref(14)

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

export function useCabinetState() {
  function toast(msg: string) {
    toastMessage.value = msg
    isToastVisible.value = true
    if (toastTimer) clearTimeout(toastTimer)
    toastTimer = setTimeout(() => {
      isToastVisible.value = false
    }, 2800)
  }

  function setScenario(scen: Scenario) {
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
  }

  function setHorizon(days: Horizon) {
    currentHorizon.value = days
    toast(`Горизонт прогноза изменён: ${days} дней`)
  }

  function applyStressLevel(lvl: StressLevel) {
    currentStressLevel.value = lvl
  }

  function toggleSplit() {
    isPaymentSplit.value = !isPaymentSplit.value
    const p = payments.value.find(item => item.id === 'pay-1')
    if (p) p.isSplit = isPaymentSplit.value
    toast(isPaymentSplit.value ? 'Платеж разделен 50% на 15.11' : 'Разбивка отменена')
  }

  function toggleFactoring() {
    isFactored.value = !isFactored.value
    const p = payments.value.find(item => item.id === 'pay-4')
    if (p) p.isFactored = isFactored.value
    toast(isFactored.value ? 'Накладная уступлена факторингу (+750к ₽)' : 'Уступка отменена')
  }

  function activateOverdraft() {
    isOverdraftActive.value = true
    toast('Овердрафт «Экспресс» на 860 000 ₽ успешно активирован!')
  }

  function addPayment(name: string, amount: number, type: 'income' | 'expense', date: string) {
    payments.value.unshift({
      id: 'custom-' + Date.now(),
      name,
      subtitle: 'Внесено вручную',
      date: date.slice(5),
      amount: type === 'income' ? Math.abs(amount) : -Math.abs(amount),
      type
    })
    toast(`${type === 'income' ? 'Поступление' : 'Расход'} (${amount.toLocaleString('ru-RU')} ₽) добавлен. Прогноз пересчитан`)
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
    setScenario,
    setHorizon,
    applyStressLevel,
    toggleSplit,
    toggleFactoring,
    activateOverdraft,
    addPayment
  }
}
