<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { isOverdraftActive } = useCabinetState()
</script>

<template>
  <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
    <div class="alfa-card p-4">
      <div class="flex items-center justify-between text-xs text-[#505759]">
        <span class="font-bold uppercase tracking-wide">На счетах Альфа-Банка</span>
        <span class="text-[11px] text-[#00A86B] font-bold">Сейчас есть</span>
      </div>
      <div class="text-2xl font-black font-num text-[#0B1F35] mt-2">
        {{ isOverdraftActive ? '3 690 000 ₽' : '2 830 000 ₽' }}
      </div>
      <div class="text-xs text-[#00A86B] font-bold mt-1">
        ↗ 420 000 ₽ за октябрь
      </div>
      <div class="mt-2 pt-2 border-t border-[#E4E6EA] space-y-1 text-[11px] font-num text-[#505759]">
        <div class="flex justify-between">
          <span>Основной р/с •4821:</span>
          <strong class="text-[#0B1F35]">{{ isOverdraftActive ? '3 310 000 ₽' : '2 450 000 ₽' }}</strong>
        </div>
        <div class="flex justify-between">
          <span>Для налогов р/с •9174:</span>
          <strong class="text-[#0B1F35]">380 000 ₽</strong>
        </div>
      </div>
    </div>

    <div class="alfa-card p-4">
      <div class="flex items-center justify-between text-xs text-[#505759]">
        <span class="font-bold uppercase tracking-wide">+ Поступления (пот)</span>
        <span class="text-[11px] text-[#00A86B] font-bold">Ожидается</span>
      </div>
      <div class="text-2xl font-black font-num text-[#00A86B] mt-2">
        +1 200 000 ₽
      </div>
      <div class="text-xs text-[#505759] mt-1">
        до 12 ноября
      </div>
      <div class="mt-3">
        <div class="w-full bg-[#E4E6EA] h-1.5 rounded-full overflow-hidden">
          <div class="bg-[#00A86B] h-full" style="width: 68%"></div>
        </div>
        <div class="text-[11px] text-[#505759] mt-1.5 flex justify-between">
          <span>2 подтверждено</span>
          <span>1 в согласовании</span>
        </div>
      </div>
    </div>

    <div class="alfa-card p-4">
      <div class="flex items-center justify-between text-xs text-[#505759]">
        <span class="font-bold uppercase tracking-wide">− Ожидаемые расходы</span>
        <span :class="['text-[11px] font-bold', isOverdraftActive ? 'text-[#00A86B]' : 'text-[#EF3124]']">
          {{ isOverdraftActive ? 'Защищено' : 'Пик 03.11' }}
        </span>
      </div>
      <div :class="['text-2xl font-black font-num mt-2', isOverdraftActive ? 'text-[#00A86B]' : 'text-[#EF3124]']">
        {{ isOverdraftActive ? '+420 000 ₽' : '-860 000 ₽' }}
      </div>
      <div :class="['text-xs font-medium mt-1', isOverdraftActive ? 'text-[#00A86B]' : 'text-[#EF3124]']">
        {{ isOverdraftActive ? 'Разрыв ликвидирован овердрафтом' : 'Прогнозируется кассовый разрыв' }}
      </div>
      <div class="mt-3">
        <div class="w-full bg-[#E4E6EA] h-1.5 rounded-full overflow-hidden">
          <div :class="['h-full', isOverdraftActive ? 'bg-[#00A86B]' : 'bg-[#EF3124]']" :style="{ width: isOverdraftActive ? '35%' : '82%' }"></div>
        </div>
        <div class="text-[11px] text-[#505759] mt-1.5 flex justify-between">
          <span>4 обязательных платежа</span>
          <span>Сырье и налоги</span>
        </div>
      </div>
    </div>

    <div class="alfa-card p-4">
      <div class="flex items-center justify-between text-xs text-[#505759]">
        <span class="font-bold uppercase tracking-wide">Финансовый резерв</span>
        <span class="text-[11px] text-[#00A86B] font-bold">Лимит 4.5 млн ₽</span>
      </div>
      <div class="text-2xl font-black font-num text-[#0B1F35] mt-2">
        1 180 000 ₽
      </div>
      <div class="text-xs text-[#00A86B] font-bold mt-1">
        Запас на 1.8 месяца
      </div>
      <div class="reserve-scale">
        <i></i>
        <b></b>
      </div>
      <div class="text-[11px] text-[#505759] mt-1">
        Выше рекомендуемого буфера (300к ₽)
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/MetricGrid.scss"></style>
