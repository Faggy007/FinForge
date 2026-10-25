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
  applyStressLevel,
  forecastData,
  formatMoney,
  isLoading
} = useCabinetState()

const canvasRef = ref<HTMLCanvasElement | null>(null)
let chartInstance: Chart | null = null

const minBalanceLabel = computed(() => {
  return formatMoney(Number(forecastData.value.minimumBalance || 0))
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

  const points = (forecastData.value.points || []) as Array<{ date: string; balance: number }>
  if (!points.length) {
    if (chartInstance) {
      chartInstance.destroy()
      chartInstance = null
    }
    return
  }

  const dates = points.map((p) => formatChartLabel(p.date))
  const baselineValues = points.map((p) => p.balance)

  const gapDate = forecastData.value.cashGapDate || forecastData.value.minimumBalanceDate
  const gapIndex = gapDate ? points.findIndex((p) => p.date === gapDate) : -1
  const drivers = (forecastData.value.drivers || []) as Array<{ date: string; impact: number; title: string }>
  const driverDates = new Set(drivers.map((driver) => driver.date))
  const minimum = Number(forecastData.value.minimumBalance || 0)
  const reserve = Number(forecastData.value.recommendedReserve || 0)
  const lineColor = minimum < 0 ? '#EF3124' : minimum < reserve ? '#E8A317' : '#17A94A'
  const fillColor = minimum < 0 ? 'rgba(239, 49, 36, 0.06)' : minimum < reserve ? 'rgba(232, 163, 23, 0.06)' : 'rgba(23, 169, 74, 0.06)'

  if (chartInstance) {
    chartInstance.data.labels = dates
    const dataset = chartInstance.data.datasets[0] as any
    if (dataset) {
      dataset.data = baselineValues
      dataset.borderColor = lineColor
      dataset.backgroundColor = fillColor
      dataset.pointRadius = (ctx: any) => ctx.dataIndex === gapIndex ? 6 : driverDates.has(points[ctx.dataIndex]?.date) ? 4 : 0
      dataset.pointBackgroundColor = (ctx: any) => ctx.dataIndex === gapIndex ? '#EF3124' : lineColor
    }
    const xScale = chartInstance.options.scales?.x as any
    if (xScale?.ticks) {
      xScale.ticks.maxTicksLimit = currentHorizon.value === 90 ? 12 : 10
    }
    chartInstance.update()
    return
  }

  chartInstance = new Chart(canvasRef.value, {
    type: 'line',
    data: {
      labels: dates,
      datasets: [
        {
          label: 'Факт + потенциальные операции',
          data: baselineValues,
          borderColor: lineColor,
          backgroundColor: fillColor,
          borderWidth: 2,
          pointRadius: (ctx: any) => ctx.dataIndex === gapIndex ? 6 : driverDates.has(points[ctx.dataIndex]?.date) ? 4 : 0,
          pointBackgroundColor: (ctx: any) => ctx.dataIndex === gapIndex ? '#EF3124' : lineColor,
          pointBorderColor: '#FFFFFF',
          pointBorderWidth: 2,
          tension: 0.25,
          fill: true
        }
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
            label: (ctx) => `Остаток: ${(ctx.parsed?.y ?? 0).toLocaleString('ru-RU')} ₽`,
            afterLabel: (ctx) => {
              const day = points[ctx.dataIndex]?.date
              return drivers
                .filter((driver) => driver.date === day)
                .map((driver) => `${driver.impact > 0 ? '+' : '−'}${Math.abs(driver.impact).toLocaleString('ru-RU')} ₽ — ${driver.title}`)
            }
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
        <h2 class="text-sm font-medium text-[#121213] tracking-tight font-heading">
          Прогноз остатка расчётного счёта (Cash-Flow)
        </h2>
        <div class="text-xs text-[#5F5F66] mt-0.5">
          Минимальный расчётный остаток —
          <strong :class="Number(forecastData.minimumBalance) < 0 ? 'text-[#EF3124]' : 'text-[#0CC44D]'">{{ minBalanceLabel }}</strong>
          ожидается {{ minBalanceDateLabel }}
        </div>
      </div>

      <div class="flex items-center w-fit self-start sm:self-auto bg-[#EDEEF0] p-0.5 rounded-10 text-xs font-num">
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
          <span class="w-3.5 h-0.5 bg-[#5F5F66] inline-block"></span>
          <span class="text-[#5F5F66] font-medium">Фактический остаток + открытые потенциалы</span>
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
