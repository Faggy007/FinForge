<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'
import MetricGrid from '../components/MetricGrid.vue'
import CashFlowChart from '../components/CashFlowChart.vue'
import QuickSolution from '../components/QuickSolution.vue'
import PaymentCalendar from '../components/PaymentCalendar.vue'
import MonthlyDynamics from '../components/MonthlyDynamics.vue'
import FundingScenarios from '../components/FundingScenarios.vue'
import DataSourcesRail from '../components/DataSourcesRail.vue'
import LiquidityLevels from '../components/LiquidityLevels.vue'
import ActiveApplication from '../components/ActiveApplication.vue'
import RecentEvents from '../components/RecentEvents.vue'

const { isOverdraftActive } = useCabinetState()
</script>

<template>
  <div class="space-y-5">
    <MetricGrid />

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
      <div class="col-span-12 lg:col-span-4 xl:col-span-3 min-w-0">
        <DataSourcesRail />
      </div>

      <div class="col-span-12 lg:col-span-8 xl:col-span-6 space-y-5 min-w-0">
        <CashFlowChart />
        <QuickSolution />
        <PaymentCalendar />
        <MonthlyDynamics />
        <FundingScenarios />
      </div>

      <div class="col-span-12 lg:col-span-12 xl:col-span-3 min-w-0">
        <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-1 gap-4 space-y-0 xl:space-y-4">
          <div class="alfa-card p-4">
            <div class="flex items-center justify-between pb-2 border-b border-[#E4E6EA]">
              <h3 class="text-xs font-black text-[#0B1F35] uppercase tracking-wide font-heading">
                Сейчас есть
              </h3>
              <span class="text-[10px] text-[#505759] font-num">р/с •4821</span>
            </div>
            
            <div class="mt-2.5">
              <div class="text-xl font-black font-num text-[#0B1F35]">
                {{ isOverdraftActive ? '3 690 000 ₽' : '2 830 000 ₽' }}
              </div>
              <div class="text-[11px] text-[#00A86B] font-bold mt-0.5">
                Основной + Налоговый счета
              </div>
            </div>

            <div class="mt-3 pt-2.5 border-t border-[#E4E6EA] space-y-2 text-xs font-num">
              <div class="flex justify-between items-center">
                <span class="text-[#505759] font-medium">+ Поступления (пот):</span>
                <strong class="text-[#00A86B] font-bold">+1 200 000 ₽</strong>
              </div>
              <div class="flex justify-between items-center">
                <span class="text-[#505759] font-medium">− Обязательные траты:</span>
                <strong class="text-[#EF3124] font-bold">−1 450 000 ₽</strong>
              </div>
            </div>
          </div>

          <LiquidityLevels />
          <ActiveApplication />
          <RecentEvents />
        </div>
      </div>
    </div>

    <div class="p-3.5 rounded-lg bg-white border border-[#E4E6EA] flex items-center gap-3 text-xs text-[#505759]">
      <div class="w-6 h-6 rounded bg-[#F2F4F7] text-[#505759] flex items-center justify-center font-bold text-xs shrink-0">
        ℹ
      </div>
      <div class="flex-1 flex flex-col sm:flex-row sm:items-center justify-between gap-1">
        <span>
          Прогноз учитывает только счета Альфа-Банка и известные регулярные операции.
        </span>
        <span class="text-[11px] font-medium text-[#718096] bg-[#F2F4F7] px-2 py-0.5 rounded border border-[#E4E6EA] shrink-0">
          Прототип работает на синтетических данных
        </span>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/RadarView.scss"></style>
