<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { isOverdraftActive, showExpressModal } = useCabinetState()
</script>

<template>
  <div class="alfa-card p-4 border border-[#CBD5E0]">
    <div class="flex items-center justify-between pb-2 border-b border-[#E4E6EA]">
      <h3 class="text-xs font-black text-[#0B1F35] uppercase tracking-wide font-heading">
        Уровни ликвидности
      </h3>
      <span class="text-[10px] text-[#505759]">Мониторинг риска</span>
    </div>

    <div class="mt-3 space-y-2.5">
      <div
        :class="[
          'p-2.5 rounded-lg border transition-all',
          isOverdraftActive ? 'border-[#00A86B] bg-[#EAF7EE]' : 'border-[#E4E6EA] bg-[#F8F9FA]'
        ]"
      >
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-1.5">
            <span class="font-black text-xs text-[#0B1F35] font-heading">I.</span>
            <strong class="text-xs text-[#0B1F35]">Уже долг</strong>
          </div>
          <span
            :class="[
              'text-[10px] font-bold px-1.5 py-0.5 rounded',
              isOverdraftActive ? 'text-[#00A86B] bg-white' : 'text-[#718096]'
            ]"
          >
            {{ isOverdraftActive ? 'Активен (860к ₽)' : '0 ₽' }}
          </span>
        </div>
        <p class="text-[11px] text-[#505759] mt-1 leading-snug">
          {{ isOverdraftActive ? 'Лимит овердрафта используется. Автопогашение с выручки.' : 'Овердрафт закрыт. Задолженности перед банком нет.' }}
        </p>
      </div>

      <div
        :class="[
          'p-2.5 rounded-lg border transition-all',
          !isOverdraftActive ? 'border-2 border-[#EF3124] bg-[#FFF5F5]' : 'border border-[#E4E6EA] bg-[#F8F9FA]'
        ]"
      >
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-1.5">
            <span :class="['font-black text-xs font-heading', !isOverdraftActive ? 'text-[#EF3124]' : 'text-[#0B1F35]']">II.</span>
            <strong :class="['text-xs', !isOverdraftActive ? 'text-[#EF3124]' : 'text-[#0B1F35]']">100% минус</strong>
          </div>
          <span
            :class="[
              'text-[10px] font-bold px-1.5 py-0.5 rounded',
              !isOverdraftActive ? 'text-[#EF3124] bg-[#FEECEC]' : 'text-[#00A86B] bg-[#EAF7EE]'
            ]"
          >
            {{ !isOverdraftActive ? 'Активен' : 'Ликвидирован' }}
          </span>
        </div>
        <p class="text-[11px] text-[#505759] mt-1 leading-snug">
          <template v-if="!isOverdraftActive">
            03 ноября прогнозируется кассовый разрыв <strong class="text-[#EF3124] font-num">-860 000 ₽</strong>. Требуется финансирование.
          </template>
          <template v-else>
            Разрыв 03 ноября закрыт лимитом овердрафта.
          </template>
        </p>
        <button
          v-if="!isOverdraftActive"
          @click="showExpressModal = true"
          class="mt-2 w-full btn-alfa-primary text-[11px] py-1"
        >
          Ликвидировать разрыв
        </button>
      </div>

      <div class="p-2.5 rounded-lg border border-[#E4E6EA] bg-[#F8F9FA] transition-all">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-1.5">
            <span class="font-black text-xs text-[#0B1F35] font-heading">III.</span>
            <strong class="text-xs text-[#0B1F35]">Зона риска</strong>
          </div>
          <span class="text-[10px] font-bold text-[#718096]">Буфер 300к ₽</span>
        </div>
        <p class="text-[11px] text-[#505759] mt-1 leading-snug">
          Контроль снижения остатка ниже резервного минимума компании.
        </p>
      </div>

      <div class="p-2.5 rounded-lg border border-[#E4E6EA] bg-[#F8F9FA] transition-all">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-1.5">
            <span class="font-black text-xs text-[#0B1F35] font-heading">IV.</span>
            <strong class="text-xs text-[#0B1F35]">ОК</strong>
          </div>
          <span class="text-[10px] font-bold text-[#718096]">Норма</span>
        </div>
        <p class="text-[11px] text-[#505759] mt-1 leading-snug">
          Финансовая устойчивость высокая, платежи обеспечены.
        </p>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/LiquidityLevels.scss"></style>
