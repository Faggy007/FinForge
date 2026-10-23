<script setup lang="ts">
import { ref, onMounted, watch, onBeforeUnmount, computed } from 'vue'
import {
  Chart,
  LineController,
  LineElement,
  PointElement,
  LinearScale,
  CategoryScale,
  Tooltip,
  Filler
} from 'chart.js'
import { useCabinetState } from '../composables/useCabinetState'

Chart.register(
  LineController,
  LineElement,
  PointElement,
  LinearScale,
  CategoryScale,
  Tooltip,
  Filler
)

const {
  currentHorizon,
  currentStressLevel,
  isOverdraftActive,
  isFactored,
  isPaymentSplit,
  applyStressLevel,
  forecastData,
  overdraftAmount,
  formatMoney,
  isLoading
} = useCabinetState()

const canvasRef = ref<HTMLCanvasElement | null>(null)
let chartInstance: Chart | null = null

const minBalanceLabel = computed(() => {
  const base = Number(forecastData.value.minimumBalance || 0)
  if (isOverdraftActive.value) {
    return formatMoney(base + overdraftAmount.value)
  }
  return formatMoney(base)
})

const minBalanceDateLabel = computed(() => {
  const raw = forecastData.value.minimumBalanceDate || forecastData.value.cashGapDate
  if (!raw || !raw.includes('-')) return raw || '—'
  const parts = raw.split('-')
  const months = ['', 'января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']
  return `${parseInt(parts[2], 10)} ${months[parseInt(parts[1], 10)] || parts[1]}`
})

function formatChartLabel(isoDate: string): string {
  const parts = isoDate.split('-')
  if (parts.length !== 3) return isoDate
  return `${parts[2]}.${parts[1]}`
}

function updateChart() {
  if (!canvasRef.value) return

  if (chartInstance) {
    chartInstance.destroy()
    chartInstance = null
  }

  const points = (forecastData.value.points || []) as Array<{ date: string; balance: number }>
  if (!points.length) return

  const dates = points.map((p) => formatChartLabel(p.date))
  const baselineValues = points.map((p) => p.balance)

  const gapDate = forecastData.value.cashGapDate || forecastData.value.minimumBalanceDate
  const gapIndex = gapDate ? points.findIndex((p) => p.date === gapDate) : -1

  const overdraftValues = baselineValues.map((val, i) => {
    let odVal = val
    if (isOverdraftActive.value) odVal += overdraftAmount.value
    if (isFactored.value) odVal += 600000
    if (isPaymentSplit.value && i >= 0) {
    }
    return odVal
  })

  const baselineColor = isOverdraftActive.value ? '#898991' : '#EF3124'
  const baselineBg = isOverdraftActive.value ? 'transparent' : 'rgba(239, 49, 36, 0.05)'
  const overdraftColor = '#17D055'
  const overdraftBg = isOverdraftActive.value ? 'rgba(23, 208, 85, 0.08)' : 'transparent'

  chartInstance = new Chart(canvasRef.value, {
    type: 'line',
    data: {
      labels: dates,
      datasets: [
        {
          label: 'Прогноз остатка',
          data: baselineValues,
          borderColor: baselineColor,
          backgroundColor: baselineBg,
          borderWidth: 2,
          pointRadius: (ctx: any) => (ctx.dataIndex === gapIndex ? 6 : 0),
          pointBackgroundColor: '#EF3124',
          pointBorderColor: '#FFFFFF',
          pointBorderWidth: 2,
          tension: 0.25,
          fill: true
        },
        ...(isOverdraftActive.value || isFactored.value
          ? [
              {
                label: 'С решениями Альфа-Банка',
                data: overdraftValues,
                borderColor: overdraftColor,
                backgroundColor: overdraftBg,
                borderWidth: 2.5,
                pointRadius: (ctx: any) => (ctx.dataIndex === gapIndex ? 5 : 0),
                pointBackgroundColor: '#17D055',
                pointBorderColor: '#FFFFFF',
                pointBorderWidth: 2,
                tension: 0.25,
                fill: true
              }
            ]
          : [])
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#212124',
          titleColor: '#FFFFFF',
          bodyColor: '#FFFFFF',
          titleFont: { family: 'Styrene UI', size: 12, weight: 500 },
          bodyFont: { family: 'Styrene UI', size: 12 },
          padding: 10,
          cornerRadius: 8,
          displayColors: false,
          callbacks: {
            label: (ctx) => `Остаток: ${(ctx.parsed?.y ?? 0).toLocaleString('ru-RU')} ₽`
          }
        }
      },
      scales: {
        y: {
          grid: {
            color: (c: any) => (c.tick?.value === 0 ? '#EF3124' : '#E7E8EB'),
            lineWidth: (c: any) => (c.tick?.value === 0 ? 1.5 : 1)
          },
          ticks: {
            color: '#898991',
            font: { family: 'Styrene UI', size: 11 },
            callback: (v) => `${(Number(v) / 1000).toFixed(0)}k ₽`
          }
        },
        x: {
          grid: { display: false },
          ticks: {
            color: '#898991',
            font: { family: 'Styrene UI', size: 11 },
            maxTicksLimit: currentHorizon.value === 90 ? 12 : 10
          }
        }
      }
    }
  })
}

onMounted(() => {
  updateChart()
})

watch(
  [
    currentHorizon,
    currentStressLevel,
    isOverdraftActive,
    isFactored,
    isPaymentSplit,
    () => forecastData.value.points
  ],
  () => {
    updateChart()
  },
  { deep: true }
)

onBeforeUnmount(() => {
  if (chartInstance) {
    chartInstance.destroy()
    chartInstance = null
  }
})
</script>

<template>
  <div class="alfa-card p-4 sm:p-5">
    <div class="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-[#E7E8EB] gap-3">
      <div>
        <h2 class="text-sm font-medium text-[#121213] tracking-tight uppercase font-heading">
          Прогноз остатка расчетного счета (Cash-Flow)
        </h2>
        <div class="text-xs text-[#5F5F66] mt-0.5">
          <span v-if="!isOverdraftActive">
            Минимальный остаток —
            <strong :class="Number(forecastData.minimumBalance) < 0 ? 'text-[#EF3124]' : 'text-[#0CC44D]'">
              {{ minBalanceLabel }}
            </strong>
            ожидается {{ minBalanceDateLabel }}
          </span>
          <span v-else>
            Прогноз скорректирован — минимальный запас
            <strong class="text-[#0CC44D]">{{ minBalanceLabel }}</strong>
            (разрыв закрыт овердрафтом)
          </span>
        </div>
      </div>

      <div class="flex items-center bg-[#EDEEF0] p-0.5 rounded-10 text-xs font-num">
        <button
          @click="applyStressLevel(0)"
          :class="['px-2.5 py-1 rounded-8 transition-all', currentStressLevel === 0 ? 'font-medium bg-white text-[#EF3124] shadow-xs' : 'font-normal text-[#5F5F66] hover:text-[#121213]']"
        >
          0
        </button>
        <button
          @click="applyStressLevel(-10)"
          :class="['px-2.5 py-1 rounded-8 transition-all', currentStressLevel === -10 ? 'font-medium bg-white text-[#EF3124] shadow-xs' : 'font-normal text-[#5F5F66] hover:text-[#121213]']"
        >
          -10%
        </button>
        <button
          @click="applyStressLevel(-20)"
          :class="['px-2.5 py-1 rounded-8 transition-all', currentStressLevel === -20 ? 'font-medium bg-white text-[#EF3124] shadow-xs' : 'font-normal text-[#5F5F66] hover:text-[#121213]']"
        >
          -20%
        </button>
      </div>
    </div>

    <div class="h-64 sm:h-72 w-full mt-3 relative">
      <div v-if="isLoading" class="chart-skeleton-overlay">
        <div class="chart-skeleton-line"></div>
      </div>
      <canvas ref="canvasRef"></canvas>
    </div>

    <div class="pt-3 mt-3 border-t border-[#E7E8EB] flex flex-wrap items-center justify-between text-xs text-[#5F5F66] gap-3">
      <div class="flex items-center gap-4 flex-wrap">
        <div class="flex items-center gap-1.5">
          <span class="w-3.5 h-0.5 bg-[#EF3124] inline-block"></span>
          <span class="text-[#EF3124] font-medium">Прогноз без кредита</span>
        </div>
        <div class="flex items-center gap-1.5" v-if="isOverdraftActive">
          <span class="w-3.5 h-0.5 bg-[#17D055] inline-block"></span>
          <span class="text-[#0CC44D] font-medium">С овердрафтом Альфа</span>
        </div>
      </div>
      <div class="text-[11px] font-num text-[#5F5F66]">
        Горизонт {{ currentHorizon }} дн., рекомендуемый резерв:
        <strong class="text-[#121213] font-medium">
          {{ Number(forecastData.recommendedReserve || 300000).toLocaleString('ru-RU') }} ₽
        </strong>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/CashFlowChart.scss"></style>
