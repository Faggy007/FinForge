<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { setScenario, showExpressModal } = useCabinetState()
</script>

<template>
  <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
    <div class="alfa-card p-4 border border-[#E4E6EA] flex flex-col justify-between">
      <div>
        <span class="text-[10px] font-bold text-[#EF3124] uppercase tracking-wider">Для устойчивости</span>
        <h4 class="text-sm font-bold text-[#0B1F35] mt-1">Закрыть временный разрыв</h4>
        <p class="text-xs text-[#505759] mt-1">
          Овердрафт или кредитная линия при риске нехватки на обязательные платежи.
        </p>
        <div class="mt-3 p-2 bg-[#F8F9FA] rounded text-[11px] flex justify-between font-num">
          <span class="text-[#505759]">Решение:</span>
          <strong class="text-[#EF3124]">Овердрафт 860к ₽</strong>
        </div>
      </div>
      <button @click="showExpressModal = true" class="mt-4 btn-alfa-secondary text-xs w-full">
        Проверить устойчивость
      </button>
    </div>

    <div class="alfa-card p-4 border border-[#E4E6EA] flex flex-col justify-between">
      <div>
        <span class="text-[10px] font-bold text-[#00A86B] uppercase tracking-wider">Для развития</span>
        <h4 class="text-sm font-bold text-[#0B1F35] mt-1">Рассчитать проект развития</h4>
        <p class="text-xs text-[#505759] mt-1">
          Оборудование, закупка товара или расширение производства с расчетом окупаемости.
        </p>
        <div class="mt-3 p-2 bg-[#F8F9FA] rounded text-[11px] flex justify-between font-num">
          <span class="text-[#505759]">Безопасный платеж:</span>
          <strong class="text-[#00A86B]">до 120 000 ₽ / мес</strong>
        </div>
      </div>
      <button @click="setScenario('growth')" class="mt-4 btn-alfa-primary text-xs w-full">
        Рассчитать финансирование
      </button>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/FundingScenarios.scss"></style>
