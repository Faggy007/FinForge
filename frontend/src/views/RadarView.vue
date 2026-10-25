<script setup lang="ts">
import MetricGrid from '../components/MetricGrid.vue'
import CashFlowChart from '../components/CashFlowChart.vue'
import GapDrivers from '../components/GapDrivers.vue'
import QuickSolution from '../components/QuickSolution.vue'
import PaymentCalendar from '../components/PaymentCalendar.vue'
import MonthlyDynamics from '../components/MonthlyDynamics.vue'
</script>

<template>
  <div class="radar-view">
    <MetricGrid />

    <div class="radar-view__grid">
      <div class="radar-view__main">
        <CashFlowChart />
        <GapDrivers />
        <PaymentCalendar />
      </div>

      <div class="radar-view__sidebar">
        <QuickSolution />
        <MonthlyDynamics />
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/RadarView.scss"></style>
