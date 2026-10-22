<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  isOverdraftActive,
  overdraftAmount,
  overdraftTerm,
  showExpressModal,
  forecastData,
  formatMoney
} = useCabinetState()

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

function formatAmount(val: number) {
  return `${val.toLocaleString('ru-RU')} ₽`
}

const gapAmount = computed(() => Math.abs(Number(forecastData.value.cashGapAmount || 860000)))
const gapDateLabel = computed(() => {
  const raw = forecastData.value.cashGapDate || forecastData.value.minimumBalanceDate || ''
  if (!raw.includes('-')) return 'в ближайшие дни'
  const parts = raw.split('-')
  const months = ['', 'янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']
  return `${parseInt(parts[2], 10)} ${months[parseInt(parts[1], 10)] || ''}`
})

const whyReasons = computed(() => [
  `Разрыв ${formatMoney(gapAmount.value)} на ${gapDateLabel.value}`,
  'Короткий горизонт — овердрафт закрывает пик выплат',
  'Без залога и поручительства',
  'Погашение при поступлении выручки на р/с'
])
</script>

<template>
  <div class="quick-solution">
    <div class="quick-solution__header">
      <div>
        <div class="quick-solution__tag">
          Предодобренное решение Альфа-Банка
        </div>
        <h3 class="quick-solution__title font-heading">
          Овердрафт «Экспресс»
        </h3>
        <p class="quick-solution__desc">
          <template v-if="!isOverdraftActive">
            Автоматическое покрытие кассового дефицита на расчётном счёте с погашением при первых поступлениях выручки.
          </template>
          <template v-else>
            Лимит овердрафта успешно подключен. Платежи контрагентам защищены от задержек.
          </template>
        </p>
      </div>

      <div class="quick-solution__stat">
        <div>
          <div class="label">Ориентир переплаты:</div>
          <div class="sub">14.5% годовых · {{ overdraftTerm }} дней</div>
        </div>
        <div class="amount">{{ costOverdraft }}</div>
      </div>
    </div>

    <div v-if="!isOverdraftActive" class="quick-solution__why">
      <div class="why-title">Почему этот продукт</div>
      <ul>
        <li v-for="(reason, idx) in whyReasons" :key="idx">{{ reason }}</li>
      </ul>
    </div>

    <div class="quick-solution__controls">
      <div class="quick-solution__sliders-box">
        <div class="slider-col">
          <div class="col-header">
            <span class="lbl">Сумма лимита</span>
            <span class="val">{{ formatAmount(overdraftAmount) }}</span>
          </div>
          <div class="slider-track">
            <input
              type="range"
              min="200000"
              max="2500000"
              step="50000"
              v-model.number="overdraftAmount"
              class="alfa-slider w-full"
            />
          </div>
        </div>

        <div class="divider"></div>

        <div class="slider-col">
          <div class="col-header">
            <span class="lbl">Срок пользования</span>
            <span class="val">{{ overdraftTerm }} дней</span>
          </div>
          <div class="slider-track">
            <input
              type="range"
              min="7"
              max="60"
              step="1"
              v-model.number="overdraftTerm"
              class="alfa-slider w-full"
            />
          </div>
        </div>
      </div>

      <button
        v-if="!isOverdraftActive"
        @click="showExpressModal = true"
        class="quick-solution__btn-action"
      >
        Запросить овердрафт онлайн
      </button>
      <div
        v-else
        class="quick-solution__status-active"
      >
        <span>✓</span> Лимит активен
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/QuickSolution.scss"></style>
