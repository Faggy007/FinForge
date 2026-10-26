<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeScenario,
  activeTab,
  isOverdraftActive,
  isPaymentSplit,
  isFactored,
  backendGapResolved,
  showExpressModal,
  forecastData,
  formatMoney
} = useCabinetState()

/** Прогноз реально закрыт: min ≥ 0 и нет отрицательного cashGap. */
const forecastGapClosed = computed(() => {
  const min = Number(forecastData.value.minimumBalance ?? 0)
  const gap = forecastData.value.cashGapAmount
  if (min < 0) return false
  if (typeof gap === 'number' && gap < 0) return false
  return true
})

/**
 * P3: «разрыв ликвидирован» только если прогноз закрыт И есть причина
 * (овердрафт / перенос / факторинг) либо бэкенд явно подтвердил.
 * Локальный isOverdraftActive без закрытого прогноза → всё ещё дефицит.
 */
const gapResolved = computed(() => {
  if (!forecastGapClosed.value) return false
  if (backendGapResolved.value) return true
  return isOverdraftActive.value || isPaymentSplit.value || isFactored.value
})

const bannerType = computed(() => {
  if (activeScenario.value === 'stable') return 'positive'
  if (activeScenario.value === 'growth') return 'common'
  // Зелёный только когда разрыв реально закрыт — не по одному флагу овердрафта
  if (gapResolved.value) return 'positive'
  if (activeScenario.value === 'gap') return 'negative'
  return 'common'
})

const gapDateLabel = computed(() => {
  const raw = forecastData.value.cashGapDate || forecastData.value.minimumBalanceDate || ''
  if (!raw.includes('-')) return raw || 'в ближайшие дни'
  const parts = raw.split('-')
  const months = ['', 'января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']
  return `${parseInt(parts[2], 10)} ${months[parseInt(parts[1], 10)] || ''}`
})

const gapTitle = computed(() => {
  const amount = Math.abs(Number(forecastData.value.cashGapAmount || forecastData.value.minimumBalance || 860000))
  return `${gapDateLabel.value} прогнозируется кассовый дефицит ${formatMoney(amount)}`
})
</script>

<template>
  <div
    id="findingBanner"
    :class="['proactive-banner', `proactive-banner--${bannerType}`]"
  >
    <div class="proactive-banner__content">
      <div
        :class="['proactive-banner__badge', `proactive-banner__badge--${bannerType}`]"
      >
        <svg v-if="bannerType === 'negative'" class="w-4 h-4" viewBox="0 0 16 16" fill="currentColor">
          <path fill-rule="evenodd" clip-rule="evenodd" d="M8 1.5C8.41421 1.5 8.75 1.83579 8.75 2.25V9C8.75 9.41421 8.41421 9.75 8 9.75C7.58579 9.75 7.25 9.41421 7.25 9V2.25C7.25 1.83579 7.58579 1.5 8 1.5ZM8 11.5C8.55228 11.5 9 11.9477 9 12.5C9 13.0523 8.55228 13.5 8 13.5C7.44772 13.5 7 13.0523 7 12.5C7 11.9477 7.44772 11.5 8 11.5Z"/>
        </svg>
        <svg v-else-if="bannerType === 'positive'" class="w-4 h-4" viewBox="0 0 16 16" fill="currentColor">
          <path fill-rule="evenodd" clip-rule="evenodd" d="M13.2071 4.79289C13.5976 5.18342 13.5976 5.81658 13.2071 6.20711L6.70711 12.7071C6.31658 13.0976 5.68342 13.0976 5.29289 12.7071L2.79289 10.2071C2.40237 9.81658 2.40237 9.18342 2.79289 8.79289C3.18342 8.40237 3.81658 8.40237 4.20711 8.79289L6 10.5858L11.7929 4.79289C12.1834 4.40237 12.8166 4.40237 13.2071 4.79289Z"/>
        </svg>
        <svg v-else class="w-4 h-4" viewBox="0 0 16 16" fill="currentColor">
          <path fill-rule="evenodd" clip-rule="evenodd" d="M8 1.5C4.41015 1.5 1.5 4.41015 1.5 8C1.5 11.5899 4.41015 14.5 8 14.5C11.5899 14.5 14.5 11.5899 14.5 8C14.5 4.41015 11.5899 1.5 8 1.5ZM7.25 4.75C7.25 4.33579 7.58579 4 8 4C8.41421 4 8.75 4.33579 8.75 4.75C8.75 5.16421 8.41421 5.5 8 5.5C7.58579 5.5 7.25 5.16421 7.25 4.75ZM7.25 7.25C7.25 6.83579 7.58579 6.5 8 6.5C8.41421 6.5 8.75 6.83579 8.75 7.25V11.25C8.75 11.6642 8.41421 12 8 12C7.58579 12 7.25 11.6642 7.25 11.25V7.25Z"/>
        </svg>
      </div>

      <div class="proactive-banner__body flex-1">

        <div v-if="activeScenario === 'stable'">
          <h2 class="title font-heading">
            Финансовое состояние в норме: запас ликвидности на 48 дней
          </h2>
          <p class="desc">
            Все обязательства обеспечены остатками и регулярным потоком эквайринга.
          </p>
        </div>

        <div v-else-if="activeScenario === 'growth'">
          <h2 class="title font-heading">
            Инвестиционный кейс: закупка оборудования на 3 500 000 ₽
          </h2>
          <p class="desc">
            Инвестиционный кредит на 36 месяцев под 14.9%. Окупаемость проекта: 22 месяца.
          </p>
        </div>

        <div v-else-if="gapResolved">
          <h2 class="title font-heading">
            Кассовый разрыв ликвидирован
          </h2>
          <p class="desc">
            <template v-if="isOverdraftActive || backendGapResolved">
              Лимит овердрафта активирован. Платежи обеспечены, списание день в день.
            </template>
            <template v-else-if="isPaymentSplit">
              Платёж поставщику перенесён — пик {{ gapDateLabel }} закрыт без кредита.
            </template>
            <template v-else>
              Факторинг ускорил поступление — пик выплат закрыт без кредитной нагрузки на баланс.
            </template>
          </p>
        </div>

        <div v-else>
          <h2 class="title font-heading">
            {{ gapTitle }}
          </h2>
          <p class="desc">
            {{ forecastData.summary || 'Сравните 3 инструмента справа: перенос платежа, факторинг или овердрафт.' }}
          </p>
        </div>
      </div>

      <div v-if="activeScenario === 'gap' && !gapResolved" class="shrink-0 self-center">
        <button @click="showExpressModal = true" class="btn-alfa-primary text-xs py-2 px-3.5">
          Смотреть варианты
        </button>
      </div>
      <div v-else-if="activeScenario === 'growth'" class="shrink-0 self-center">
        <button @click="activeTab = 'solutions'" class="btn-alfa-primary text-xs py-2 px-3.5">
          Подобрать инвесткредит
        </button>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ProactiveBanner.scss"></style>
