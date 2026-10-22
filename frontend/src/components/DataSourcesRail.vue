<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { isOverdraftActive, showEventDialog } = useCabinetState()
</script>

<template>
  <div class="data-sources-rail">
    <div class="data-sources-rail__card">
      <div class="card-header">
        <h3 class="title font-heading">
          Источники данных
        </h3>
        <span class="text-xs text-[#01A53D] font-medium">
          Синхронизировано
        </span>
      </div>

      <div class="sources-list">
        <div class="source-item">
          <div>
            <div class="name">Выписки Альфа-Банка</div>
            <div class="meta">Расчетный и налоговый счета</div>
          </div>
          <span class="source-meta">2 счёта</span>
        </div>

        <div class="source-item">
          <div>
            <div class="name">1С:Предприятие 8.3</div>
            <div class="meta">Плановые начисления и зарплата</div>
          </div>
          <span class="source-meta">Подключено</span>
        </div>

        <div class="source-item">
          <div>
            <div class="name">ЭДО Диадок / СБИС</div>
            <div class="meta">Входящие/исходящие УПД</div>
          </div>
          <span class="source-meta">14 счетов</span>
        </div>
      </div>
    </div>

    <div class="data-sources-rail__card">
      <div class="card-header">
        <h3 class="title font-heading">
          Параметры риска
        </h3>
        <span class="text-xs text-alfa-slate">Буфер</span>
      </div>

      <div class="space-y-2.5 text-xs">
        <div class="flex justify-between items-center">
          <span class="text-alfa-slate">Неснижаемый буфер:</span>
          <span class="font-num font-semibold text-alfa-dark-text">300 000 ₽</span>
        </div>
        <div class="flex justify-between items-center">
          <span class="text-alfa-slate">Пик кассового дефицита:</span>
          <span class="font-num font-semibold text-alfa-red">03 ноября 2026</span>
        </div>
        <div class="flex justify-between items-center">
          <span class="text-alfa-slate">Статус покрытия:</span>
          <span class="font-medium text-xs" :class="isOverdraftActive ? 'text-[#01A53D]' : 'text-alfa-red'">
            {{ isOverdraftActive ? 'Закрыт овердрафтом' : 'Требует покрытия' }}
          </span>
        </div>
      </div>
    </div>

    <div class="data-sources-rail__add-card">
      <div>
        <h3 class="title font-heading">Планируемый платеж</h3>
        <p class="desc">Внесите счет контрагента или ожидаемую накладную</p>
      </div>
      <button @click="showEventDialog = true" class="btn-alfa-secondary w-full text-xs">
        + Внести операцию вручную
      </button>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/DataSourcesRail.scss"></style>
