<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'
import InfoTooltip from './InfoTooltip.vue'

const {
  activeScenario,
  activeTab,
  isOverdraftActive,
  isPaymentSplit,
  isFactored,
  overdraftAmount,
  overdraftTerm,
  showExpressModal,
  forecastData,
  payments,
  formatMoney,
  toggleSplit,
  toggleFactoring
} = useCabinetState()

const gapClosed = computed(
  () =>
    isOverdraftActive.value ||
    isPaymentSplit.value ||
    isFactored.value ||
    Number(forecastData.value.cashGapAmount ?? -1) >= 0
)

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

const costFactoring = '~12 000 ₽'

const factoringEvent = computed(() =>
  payments.value.find((item) => item.canFactor || item.type === 'income' || item.id === 'event-income-001')
)
const splitEvent = computed(() =>
  payments.value.find((item) => item.canSplit || item.category === 'SUPPLIER' || item.id === 'event-supplier-001')
)

const options = computed(() => [
  {
    id: 'split',
    title: 'Перенос платежа поставщику',
    meta: splitEvent.value ? `Перенос: ${splitEvent.value.name} (${formatMoney(splitEvent.value.amount)})` : 'Договорное дробление в календаре',
    cost: '0 ₽',
    costHint: 'без комиссии банка',
    active: isPaymentSplit.value,
    disabled: isOverdraftActive.value,
    actionLabel: isPaymentSplit.value ? 'Отменить перенос' : 'Применить'
  },
  {
    id: 'factor',
    title: 'Факторинг дебиторки',
    meta: factoringEvent.value ? `Накладная: ${factoringEvent.value.name} (${formatMoney(factoringEvent.value.amount)})` : 'Накладная дебитора',
    cost: costFactoring,
    costHint: 'разовая комиссия, без долга на балансе',
    active: isFactored.value,
    disabled: isOverdraftActive.value,
    actionLabel: isFactored.value ? 'Отменить уступку' : 'Уступить в факторинг'
  },
  {
    id: 'overdraft',
    title: 'Овердрафт «Экспресс»',
    meta: `14.5% годовых, ${overdraftTerm.value} дн., зачисление за 1 мин`,
    cost: costOverdraft.value,
    costHint: 'проценты за период',
    active: isOverdraftActive.value,
    disabled: false,
    actionLabel: isOverdraftActive.value ? 'Лимит активен' : 'Запросить овердрафт'
  }
])

function applyOption(id: string) {
  if (id === 'split') toggleSplit()
  else if (id === 'factor') toggleFactoring()
  else if (id === 'overdraft' && !isOverdraftActive.value) showExpressModal.value = true
}
</script>

<template>
  <div class="quick-solution">
    <template v-if="activeScenario === 'stable'">
      <div class="quick-solution__tag quick-solution__tag--ok">Ликвидность в норме</div>
      <h3 class="quick-solution__title font-heading">Запас без кассового разрыва</h3>
      <p class="quick-solution__desc">
        Обязательства покрыты остатком и регулярным эквайрингом. Кредитный инструмент не требуется.
      </p>
      <div class="quick-solution__status-active">✓ Финансовое состояние устойчиво</div>
    </template>

    <template v-else-if="activeScenario === 'growth'">
      <div class="quick-solution__tag">Инвестиционный кейс</div>
      <h3 class="quick-solution__title font-heading">ЧПУ-оборудование 3,5 млн ₽</h3>
      <p class="quick-solution__desc">
        Подберите кредит на развитие или лизинг — окупаемость проекта около 22 месяцев.
      </p>
      <button class="quick-solution__btn-action" @click="activeTab = 'solutions'">
        К подбору финансирования
      </button>
    </template>

    <template v-else>
      <div class="quick-solution__header">
        <div>
          <div class="quick-solution__tag">Вместо одного кредита</div>
          <h3 class="quick-solution__title font-heading">3 способа закрыть разрыв</h3>
          <p class="quick-solution__desc">
            <template v-if="!gapClosed">
              Сравните переплату и выберите инструмент под задачу — не только овердрафт.
            </template>
            <template v-else>
              Кассовый пик закрыт
              <span v-if="isPaymentSplit"> переносом платежа</span>
              <span v-else-if="isFactored"> факторингом</span>
              <span v-else-if="isOverdraftActive"> овердрафтом</span>.
              Можно сбросить сценарием «Разрыв».
            </template>
          </p>
        </div>
      </div>

      <div v-if="gapClosed && isOverdraftActive" class="quick-solution__status-active mt-3">
        ✓ Лимит овердрафта активен: {{ formatMoney(overdraftAmount) }}
      </div>

      <div class="quick-solution__options">
        <div
          v-for="opt in options"
          :key="opt.id"
          :class="[
            'quick-solution__option',
            opt.active && 'is-active',
            opt.disabled && 'is-disabled'
          ]"
        >
          <div class="option-top">
            <div class="option-title">
              {{ opt.title }}
              <InfoTooltip v-if="opt.id === 'factor'" text="Получение денег за поставленный товар до оплаты покупателем" />
            </div>
            <div :class="['option-cost', opt.cost === '0 ₽' && 'is-free']">{{ opt.cost }}</div>
          </div>
          <div class="option-meta">{{ opt.meta }}</div>
          <div class="option-hint">{{ opt.costHint }}</div>
          <button
            class="option-btn"
            :disabled="opt.disabled || (opt.id === 'overdraft' && isOverdraftActive)"
            @click="applyOption(opt.id)"
          >
            {{ opt.actionLabel }}
          </button>
        </div>
      </div>
    </template>
  </div>
</template>

<style lang="scss" src="@/styles/QuickSolution.scss"></style>
