<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  isOverdraftActive,
  overdraftAmount,
  overdraftTerm,
  showExpressModal
} = useCabinetState()

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

function formatAmount(val: number) {
  return `${val.toLocaleString('ru-RU')} ₽`
}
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
            Автоматическое покрытие кассового дефицита на расчетном счете •4821 с погашением при первых поступлениях выручки.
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
        Подключить овердрафт онлайн
      </button>
      <div
        v-else
        class="quick-solution__status-active"
      >
        <span>✓</span> Лимит активен на счете •4821
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/QuickSolution.scss"></style>
