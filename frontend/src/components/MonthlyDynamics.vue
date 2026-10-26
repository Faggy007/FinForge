<script setup lang="ts">
import { computed, ref } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const { cashFlowHistory, formatMoney } = useCabinetState()

const MONTHS_RU = ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек']
const hoveredKey = ref<string | null>(null)

const maxVal = computed(() => {
  const rows = cashFlowHistory.value || []
  return Math.max(
    ...rows.flatMap((r) => [Number(r.income || 0), Number(r.expense || 0)]),
    1
  )
})

const yTicks = computed(() => {
  const top = maxVal.value
  const mid = Math.round(top / 2)
  return [
    { label: formatShort(top), pct: 100 },
    { label: formatShort(mid), pct: 50 },
    { label: '0', pct: 0 }
  ]
})

function formatShort(value: number): string {
  const abs = Math.abs(value)
  if (abs >= 1_000_000) return `${(value / 1_000_000).toFixed(1).replace('.0', '')} млн`
  if (abs >= 1_000) return `${Math.round(value / 1_000)} тыс`
  return String(Math.round(value))
}

const bars = computed(() => {
  const rows = cashFlowHistory.value || []
  if (!rows.length) return []
  const ceiling = maxVal.value
  return rows.map((row, idx) => {
    const income = Number(row.income || 0)
    const expense = Number(row.expense || 0)
    const monthIdx = parseInt(String(row.month).split('-')[1] || '1', 10) - 1
    return {
      key: row.month || String(idx),
      label: MONTHS_RU[monthIdx] || row.month,
      income,
      expense,
      incomePct: Math.max(income > 0 ? 2 : 0, Math.round((income / ceiling) * 100)),
      expensePct: Math.max(expense > 0 ? 2 : 0, Math.round((expense / ceiling) * 100)),
      active: idx === rows.length - 1
    }
  })
})

const hoveredBar = computed(() => bars.value.find((b) => b.key === hoveredKey.value) || null)

const avgIncome = computed(() => {
  const rows = cashFlowHistory.value || []
  if (!rows.length) return 0
  return Math.round(rows.reduce((s, r) => s + Number(r.income || 0), 0) / rows.length)
})

const currentNet = computed(() => {
  const rows = cashFlowHistory.value || []
  if (!rows.length) return 0
  return Number(rows[rows.length - 1]?.netCashFlow || 0)
})

const periodLabel = computed(() => {
  const rows = cashFlowHistory.value || []
  if (!rows.length) return 'нет данных выписки'
  const first = String(rows[0].month || '')
  const last = String(rows[rows.length - 1].month || '')
  const fmt = (ym: string) => {
    const [y, m] = ym.split('-')
    const idx = parseInt(m || '1', 10) - 1
    return `${MONTHS_RU[idx] || m} ${y || ''}`.trim()
  }
  if (first && last && first !== last) return `${fmt(first)} — ${fmt(last)} · из выписки`
  return `${fmt(last || first)} · из выписки`
})
</script>

<template>
  <div class="monthly-dynamics-card" id="analytics">
    <div class="header">
      <div>
        <h3 class="title font-heading">
          Динамика: Поступления и расходы
        </h3>
        <div class="text-[10px] text-[#5F5F66]">{{ periodLabel }} ({{ bars.length || 0 }} мес.)</div>
      </div>
      <div class="flex items-center gap-3 text-xs text-[#5F5F66]">
        <span class="flex items-center gap-1.5"><i class="w-2.5 h-2.5 rounded bg-[#17D055] inline-block"></i> Поступления</span>
        <span class="flex items-center gap-1.5"><i class="w-2.5 h-2.5 rounded bg-[#EF3124] inline-block"></i> Расходы</span>
      </div>
    </div>

    <div class="bar-chart" v-if="bars.length" @mouseleave="hoveredKey = null">
      <div class="y-axis">
        <span v-for="tick in yTicks" :key="tick.label">{{ tick.label }}</span>
      </div>
      <div class="chart-plot">
        <div class="y-lines"><i></i><i></i><i></i><i></i></div>
        <div
          v-for="bar in bars"
          :key="bar.key"
          :class="['bar-group', bar.active && 'active', hoveredKey === bar.key && 'hovered']"
          @mouseenter="hoveredKey = bar.key"
        >
          <div class="bars">
            <i
              :style="{ height: bar.incomePct + '%' }"
              :title="`Поступления: ${formatMoney(bar.income)}`"
            ></i>
            <b
              :style="{ height: bar.expensePct + '%' }"
              :title="`Расходы: ${formatMoney(bar.expense)}`"
            ></b>
          </div>
          <span>{{ bar.label }}</span>
        </div>

        <div v-if="hoveredBar" class="bar-tooltip">
          <div class="bar-tooltip__month">{{ hoveredBar.label }}</div>
          <div class="bar-tooltip__row income">
            <span>Поступления</span>
            <strong>{{ formatMoney(hoveredBar.income) }}</strong>
          </div>
          <div class="bar-tooltip__row expense">
            <span>Расходы</span>
            <strong>{{ formatMoney(hoveredBar.expense) }}</strong>
          </div>
        </div>
      </div>
    </div>
    <div v-else class="text-xs text-[#5F5F66] py-6 text-center">
      Нет данных по операциям за период
    </div>

    <div class="mt-3 pt-3 border-t border-[#E7E8EB] flex justify-between text-xs">
      <div>
        <span class="text-[#5F5F66]">Средний приток:</span>
        <strong class="font-num text-[#121213] ml-1">{{ formatMoney(avgIncome) }}</strong>
      </div>
      <div>
        <span class="text-[#5F5F66]">Чистый поток:</span>
        <strong :class="['font-num ml-1', currentNet >= 0 ? 'text-[#17D055]' : 'text-[#EF3124]']">
          {{ currentNet > 0 ? '+' : '' }}{{ formatMoney(currentNet) }}
        </strong>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/MonthlyDynamics.scss"></style>
