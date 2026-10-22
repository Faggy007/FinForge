<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { setScenario, showExpressModal } = useCabinetState()
</script>

<template>
  <div class="funding-scenarios">
    <div class="funding-scenarios__card">
      <div>
        <span class="tag-stability">Для устойчивости</span>
        <h4 class="title">Закрыть временный разрыв</h4>
        <p class="desc">
          Овердрафт или кредитная линия при риске нехватки на обязательные платежи.
        </p>
        <div class="meta-box">
          <span class="text-[#5F5F66]">Решение:</span>
          <strong class="val-red">Овердрафт 860к ₽</strong>
        </div>
      </div>
      <button @click="setScenario('gap'); showExpressModal = true" class="btn-action-sec">
        Проверить устойчивость
      </button>
    </div>

    <div class="funding-scenarios__card">
      <div>
        <span class="tag-growth">Для развития</span>
        <h4 class="title">Рассчитать проект развития</h4>
        <p class="desc">
          Оборудование, закупка товара или расширение производства с расчетом окупаемости.
        </p>
        <div class="meta-box">
          <span class="text-[#5F5F66]">Безопасный платеж:</span>
          <strong class="val-green">до 120 000 ₽ / мес</strong>
        </div>
      </div>
      <button @click="setScenario('growth')" class="btn-action-pri">
        Рассчитать финансирование
      </button>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/FundingScenarios.scss"></style>
