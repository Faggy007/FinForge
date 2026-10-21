<script setup lang="ts">
import { ref, onMounted, watch, onBeforeUnmount } from 'vue'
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
import type { StressLevel } from '../types'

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
  applyStressLevel
} = useCabinetState()

const canvasRef = ref<HTMLCanvasElement | null>(null)
let chartInstance: Chart | null = null

function updateChart() {
  if (!canvasRef.value) return

  if (chartInstance) {
    chartInstance.destroy()
    chartInstance = null
  }

  const ctx = canvasRef.value.getContext('2d')
  if (!ctx) return

  const allLabels = [
    '21 Окт (Факт)',
    '24 Окт',
    '28 Окт (Платежи)',
    '03 Ноя (Пик)',
    '08 Ноя (Дебитор)',
    '15 Ноя',
    '25 Ноя',
    '05 Дек',
    '20 Дек'
  ]

  const baseDeficit = (isFactored.value ? 560 : 0) + (isPaymentSplit.value ? 560 : 0)

  let fullBaseline = [1420, 1250, 120, -860 + baseDeficit, 180 + baseDeficit, 490, 890, 1250, 1600]
  let fullOverdraft = [1420, 1250, 860, 480, 920, 1210, 1650, 1980, 2300]

  if (currentStressLevel.value === 0) {
    fullBaseline = [1420, 1280, 220, -510 + baseDeficit, 390 + baseDeficit, 720, 1150, 1580, 1950]
    fullOverdraft = [1420, 1280, 960, 580, 990, 1320, 1750, 2180, 2550]
  } else if (currentStressLevel.value === -10) {
    fullBaseline = [1420, 1260, 170, -620 + baseDeficit, 280 + baseDeficit, 590, 990, 1380, 1740]
    fullOverdraft = [1420, 1260, 910, 520, 950, 1260, 1660, 2050, 2410]
  }

  let count = 9
  if (currentHorizon.value === 30) count = 5
  else if (currentHorizon.value === 60) count = 7
  else count = 9

  const labels = allLabels.slice(0, count)
  const baselineData = fullBaseline.slice(0, count)
  const overdraftData = fullOverdraft.slice(0, count)

  const baselineColor = isOverdraftActive.value ? '#A0AEC0' : '#EF3124'
  const baselineBg = isOverdraftActive.value ? 'transparent' : 'rgba(239, 49, 36, 0.05)'
  const baselineDash = isOverdraftActive.value ? [4, 4] : []
  const overdraftColor = '#00A86B'
  const overdraftBg = isOverdraftActive.value ? 'rgba(0, 168, 107, 0.08)' : 'transparent'
  const overdraftDash = isOverdraftActive.value ? [] : [4, 4]
  const overdraftWidth = isOverdraftActive.value ? 3.5 : 2

  chartInstance = new Chart(ctx, {
    type: 'line',
    data: {
      labels: labels,
      datasets: [
        {
          label: isOverdraftActive.value
            ? 'Исторический прогноз без кредита'
            : `Прогноз без кредита (${currentStressLevel.value}%)`,
          data: baselineData,
          borderColor: baselineColor,
          backgroundColor: baselineBg,
          borderWidth: isOverdraftActive.value ? 1.5 : 2.5,
          borderDash: baselineDash,
          tension: 0.25,
          fill: !isOverdraftActive.value,
          pointRadius: isOverdraftActive.value ? 2 : 3,
          pointBackgroundColor: baselineColor
        },
        {
          label: isOverdraftActive.value
            ? 'Фактическая ликвидность с овердрафтом'
            : 'С овердрафтом Альфа (860к ₽)',
          data: overdraftData,
          borderColor: overdraftColor,
          backgroundColor: overdraftBg,
          borderWidth: overdraftWidth,
          borderDash: overdraftDash,
          tension: 0.25,
          fill: isOverdraftActive.value,
          pointRadius: isOverdraftActive.value ? 4 : 3,
          pointBackgroundColor: overdraftColor
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0B1F35',
          titleFont: { family: 'Styrene UI', size: 12, weight: 'bold' },
          bodyFont: { family: 'Styrene UI', size: 12, weight: 'normal' },
          padding: 8,
          cornerRadius: 6,
          callbacks: {
            label: (c: any) => {
              const val = Math.round(c.parsed.y * 1000)
              return ` ${c.dataset.label}: ${val.toLocaleString('ru-RU')} ₽`
            }
          }
        }
      },
      scales: {
        y: {
          grid: {
            color: (c: any) => (c.tick?.value === 0 ? '#EF3124' : '#E4E6EA'),
            lineWidth: (c: any) => (c.tick?.value === 0 ? 2 : 1)
          },
          ticks: {
            color: '#718096',
            font: { family: 'Styrene UI', size: 11 },
            callback: (v: any) => v + 'к ₽'
          }
        },
        x: {
          grid: { display: false },
          ticks: { color: '#718096', font: { family: 'Styrene UI', size: 11 } }
        }
      }
    }
  })
}

onMounted(() => {
  updateChart()
})

watch(
  [currentHorizon, currentStressLevel, isOverdraftActive, isFactored, isPaymentSplit],
  () => {
    updateChart()
  }
)

onBeforeUnmount(() => {
  if (chartInstance) {
    chartInstance.destroy()
    chartInstance = null
  }
})
</script>

<template>
  <div class="alfa-card p-5">
    <div class="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-[#E4E6EA] gap-3">
      <div>
        <div class="flex items-center gap-2">
          <h2 class="text-sm font-extrabold text-[#0B1F35] tracking-tight uppercase font-heading">
            Горизонт ликвидности (Cash Flow)
          </h2>
        </div>
        <div class="text-xs text-[#505759] mt-0.5">
          <template v-if="!isOverdraftActive">
            Минимальный остаток — <strong class="text-[#EF3124]">-860 000 ₽</strong> ожидается 03 ноября
          </template>
          <template v-else>
            Прогноз скорректирован — минимальный запас <strong class="text-[#00A86B]">+420 000 ₽</strong> (разрыв устранен)
          </template>
        </div>
      </div>

      <div class="flex items-center bg-[#F2F4F7] p-0.5 rounded-lg border border-[#E4E6EA] text-xs font-num">
        <span class="text-[10px] font-bold text-[#505759] px-2 hidden sm:inline">Стресс:</span>
        <button
          @click="applyStressLevel(0)"
          :class="['px-2.5 py-0.5 rounded transition-colors', currentStressLevel === 0 ? 'font-bold bg-white text-[#EF3124] shadow-xs border border-[#CBD5E0]' : 'font-medium text-[#505759] hover:text-[#0B1F35]']"
        >
          0%
        </button>
        <button
          @click="applyStressLevel(-10)"
          :class="['px-2.5 py-0.5 rounded transition-colors', currentStressLevel === -10 ? 'font-bold bg-white text-[#EF3124] shadow-xs border border-[#CBD5E0]' : 'font-medium text-[#505759] hover:text-[#0B1F35]']"
        >
          -10%
        </button>
        <button
          @click="applyStressLevel(-20)"
          :class="['px-2.5 py-0.5 rounded transition-colors', currentStressLevel === -20 ? 'font-bold bg-white text-[#EF3124] shadow-xs border border-[#CBD5E0]' : 'font-medium text-[#505759] hover:text-[#0B1F35]']"
        >
          -20%
        </button>
      </div>
    </div>

    <div class="w-full h-[290px] relative mt-4 overflow-hidden">
      <canvas ref="canvasRef"></canvas>
    </div>

    <div class="pt-3 mt-3 border-t border-[#E4E6EA] flex flex-wrap items-center justify-between text-xs text-[#505759] gap-3">
      <div class="flex items-center gap-4">
        <span class="flex items-center gap-1.5 font-bold">
          <span class="w-3 h-1 bg-[#EF3124] inline-block"></span>
          <span class="text-[#EF3124]">Без кредита (дефицит ниже нуля)</span>
        </span>
        <span class="flex items-center gap-1.5 font-bold">
          <span class="w-3 h-1 bg-[#00A86B] inline-block"></span>
          <span class="text-[#00A86B]">С овердрафтом Альфа (&gt; 380к ₽)</span>
        </span>
      </div>
      <div class="text-[11px] font-num text-[#505759]">
        Нулевой порог <span class="text-[#EF3124] font-bold">0 ₽</span> · Буфер: <strong class="text-[#0B1F35]">300 000 ₽</strong>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/CashFlowChart.scss"></style>
