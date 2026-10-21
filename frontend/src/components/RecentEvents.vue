<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { activeTab } = useCabinetState()
</script>

<template>
  <div class="alfa-card p-4">
    <div class="flex items-center justify-between pb-2 border-b border-[#E4E6EA]">
      <h3 class="text-xs font-black text-[#0B1F35] uppercase tracking-wide font-heading">
        События
      </h3>
      <button @click="activeTab = 'feed'" class="text-[11px] font-bold text-[#EF3124] hover:underline">
        Все (4) →
      </button>
    </div>

    <div class="divide-y divide-[#E4E6EA] mt-2 text-xs">
      <div class="py-1.5 flex items-start justify-between gap-2">
        <div>
          <div class="font-bold text-[#EF3124]">Кассовый разрыв 03.11</div>
          <div class="text-[10px] text-[#505759]">Дефицит 860 000 ₽</div>
        </div>
        <span class="text-[10px] font-num text-[#505759] shrink-0">09:15</span>
      </div>
      <div class="py-1.5 flex items-start justify-between gap-2">
        <div>
          <div class="font-bold text-[#0B1F35]">Перенос накладной</div>
          <div class="text-[10px] text-[#505759]">ООО «Вектор-Снаб» (+750к ₽)</div>
        </div>
        <span class="text-[10px] font-num text-[#505759] shrink-0">Вчера</span>
      </div>
      <div class="py-1.5 flex items-start justify-between gap-2">
        <div>
          <div class="font-bold text-[#0B1F35]">Списание ЕНП (налоги)</div>
          <div class="text-[10px] text-[#505759]">ЕНП 420 000 ₽</div>
        </div>
        <span class="text-[10px] font-num text-[#505759] shrink-0">19 окт</span>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/RecentEvents.scss"></style>
