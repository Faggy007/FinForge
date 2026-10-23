<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeTab,
  balancesData,
  cashFlowSummary,
  forecastData,
  formatMoney,
  isLoading
} = useCabinetState()

const totalBalance = computed(() => {
  return Number(balancesData.value.total || 0)
})

const primaryBalance = computed(() => {
  const accounts = balancesData.value.accounts || []
  const primary = accounts.find((a: any) => a.isPrimary) || accounts[0]
  return Number(primary?.balance || 0)
})

const taxBalance = computed(() => {
  const accounts = balancesData.value.accounts || []
  if (accounts.length < 2) return 0
  return Number(accounts[1]?.balance || 0)
})

const gapAmount = computed(() => {
  return Number(forecastData.value.minimumBalance || 0)
})

const gapDateLabel = computed(() => {
  const raw = forecastData.value.minimumBalanceDate || forecastData.value.cashGapDate
  if (!raw || !String(raw).includes('-')) return '—'
  const parts = String(raw).split('-')
  const months = ['', 'янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']
  return `${parseInt(parts[2], 10)} ${months[parseInt(parts[1], 10)] || parts[1]}`
})

const incomeTotal = computed(() => Number(cashFlowSummary.value.potentialIncome || 0))
const incomeCount = computed(() => Number(cashFlowSummary.value.potentialIncomeCount || 0))
</script>

<template>
  <div class="metric-grid">
    <div :class="['metric-grid__card', isLoading && 'metric-grid__card--loading']">
      <template v-if="isLoading">
        <div class="card-header">
          <span class="skeleton-line skeleton-line--title"></span>
          <span class="skeleton-line skeleton-line--meta"></span>
        </div>
        <div class="skeleton-line skeleton-line--amount"></div>
        <div class="card-footer">
          <span class="skeleton-line skeleton-line--footer"></span>
        </div>
      </template>
      <template v-else>
        <div class="card-header">
          <span class="card-title">Остаток на счетах</span>
          <span class="card-meta">р/с {{ (balancesData.accounts?.[0]?.maskedNumber || '•••• ----').replace('•••• ', '•') }}</span>
        </div>
        <div class="card-amount">
          {{ formatMoney(totalBalance) }}
        </div>
        <div class="card-footer">
          <div class="sub-item">
            <span>Основной:</span>
            <strong>{{ formatMoney(primaryBalance) }}</strong>
          </div>
          <div class="sub-item" v-if="taxBalance > 0">
            <span>Налоговый:</span>
            <strong>{{ formatMoney(taxBalance) }}</strong>
          </div>
        </div>
      </template>
    </div>

    <div :class="['metric-grid__card', isLoading && 'metric-grid__card--loading', gapAmount < 0 && 'metric-grid__card--alert']">
      <template v-if="isLoading">
        <div class="card-header">
          <span class="skeleton-line skeleton-line--title"></span>
          <span class="skeleton-line skeleton-line--meta"></span>
        </div>
        <div class="skeleton-line skeleton-line--amount"></div>
        <div class="card-footer">
          <span class="skeleton-line skeleton-line--footer"></span>
        </div>
      </template>
      <template v-else>
        <div class="card-header">
          <span class="card-title">Прогноз разрыва</span>
          <span class="card-meta">{{ gapDateLabel }}</span>
        </div>
        <div :class="['card-amount', gapAmount >= 0 ? 'text-[#01A53D]' : 'text-alfa-red']">
          {{ gapAmount > 0 ? '+' : '' }}{{ formatMoney(gapAmount) }}
        </div>
        <div class="card-footer">
          <span class="risk-summary text-xs text-alfa-slate">
            {{ forecastData.summary || 'Прогноз по банковским данным и платежному календарю' }}
          </span>
          <button type="button" class="risk-action" @click="activeTab = 'solutions'">
            {{ gapAmount < 0 ? 'Подобрать решение банка' : 'Посмотреть предложения' }}
          </button>
        </div>
      </template>
    </div>

    <div :class="['metric-grid__card', isLoading && 'metric-grid__card--loading']">
      <template v-if="isLoading">
        <div class="card-header">
          <span class="skeleton-line skeleton-line--title"></span>
          <span class="skeleton-line skeleton-line--meta"></span>
        </div>
        <div class="skeleton-line skeleton-line--amount"></div>
        <div class="card-footer">
          <span class="skeleton-line skeleton-line--footer"></span>
        </div>
      </template>
      <template v-else>
        <div class="card-header">
          <span class="card-title">Плановые поступления</span>
          <span class="card-meta">{{ incomeCount }} событий</span>
        </div>
        <div class="card-amount text-[#01A53D]">
          +{{ formatMoney(incomeTotal) }}
        </div>
        <div class="card-footer">
          <span class="text-xs text-alfa-slate">
            Потенциальный слой платежного календаря
          </span>
        </div>
      </template>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/MetricGrid.scss"></style>
