<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { isOverdraftActive } = useCabinetState()
</script>

<template>
  <div class="metric-grid">
    <div class="metric-grid__card">
      <div class="card-header">
        <span class="card-title">Остаток на счетах</span>
        <span class="card-meta">р/с •4821</span>
      </div>
      <div class="card-amount">
        {{ isOverdraftActive ? '3 690 000 ₽' : '2 830 000 ₽' }}
      </div>
      <div class="card-footer">
        <div class="sub-item">
          <span>Основной:</span>
          <strong>{{ isOverdraftActive ? '3 310 000 ₽' : '2 450 000 ₽' }}</strong>
        </div>
        <div class="sub-item">
          <span>Налоговый:</span>
          <strong>380 000 ₽</strong>
        </div>
      </div>
    </div>

    <div :class="['metric-grid__card', !isOverdraftActive && 'metric-grid__card--alert']">
      <div class="card-header">
        <span class="card-title">Прогноз разрыва</span>
        <span class="card-meta">03 ноября</span>
      </div>
      <div :class="['card-amount', isOverdraftActive ? 'text-[#01A53D]' : 'text-alfa-red']">
        {{ isOverdraftActive ? '+420 000 ₽' : '−860 000 ₽' }}
      </div>
      <div class="card-footer">
        <span class="text-xs text-alfa-slate">
          {{ isOverdraftActive ? 'Овердрафт «Экспресс» активен' : 'Списания СеверСталь + ЕНП' }}
        </span>
      </div>
    </div>

    <div class="metric-grid__card">
      <div class="card-header">
        <span class="card-title">Плановые поступления</span>
        <span class="card-meta">до 12 ноя</span>
      </div>
      <div class="card-amount text-[#01A53D]">
        +1 950 000 ₽
      </div>
      <div class="card-footer">
        <span class="text-xs text-alfa-slate">
          2 накладных: ООО «Вектор-Снаб» и эквайринг
        </span>
      </div>
    </div>

    <div class="metric-grid__card">
      <div class="card-header">
        <span class="card-title">Лимит овердрафта</span>
        <span class="card-meta">14.5% годовых</span>
      </div>
      <div class="card-amount">
        1 500 000 ₽
      </div>
      <div class="card-footer">
        <span class="text-xs text-alfa-slate">
          Предодобрено без залога и поручительства
        </span>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/MetricGrid.scss"></style>
