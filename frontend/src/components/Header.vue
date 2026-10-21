<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeScenario,
  setScenario,
  activeTab,
  isOverdraftActive,
  isBackendConnected,
  lastSyncTime,
  syncWithBackend,
  isLoading
} = useCabinetState()
</script>

<template>
  <header class="bg-white border-b border-[#E4E6EA] sticky top-0 z-40 select-none shadow-xs px-4 sm:px-6 min-h-[64px] h-auto py-2.5 flex items-center justify-between gap-3 flex-wrap lg:flex-nowrap">
    <div class="flex items-center gap-3">
      <div class="flex lg:hidden items-center gap-2 shrink-0">
        <div class="w-7 h-7 rounded bg-[#EF3124] text-white flex items-center justify-center font-bold text-xs">А</div>
      </div>
      <div>
        <p class="text-[10px] font-bold uppercase tracking-wider text-[#718096]">ФИНАНСОВЫЙ ЦЕНТР</p>
        <h1 class="text-base sm:text-lg font-black text-[#0B1F35] font-heading leading-tight">Добрый день, Алексей</h1>
      </div>
    </div>

    <div class="flex items-center gap-3 sm:gap-4 shrink-0">
      <div class="flex items-center bg-[#F2F4F7] p-0.5 rounded-lg border border-[#E4E6EA] text-xs">
        <span class="text-[11px] font-bold text-[#505759] px-1.5 hidden 2xl:inline">Сценарий:</span>
        <button 
          @click="setScenario('gap')" 
          :class="['px-2.5 py-1 rounded font-bold transition-all', activeScenario === 'gap' ? 'bg-white text-[#0B1F35] shadow-xs border border-[#CBD5E0]' : 'text-[#505759] hover:text-[#0B1F35]']"
        >
          Разрыв (-860к ₽)
        </button>
        <button 
          @click="setScenario('growth')" 
          :class="['px-2.5 py-1 rounded font-medium transition-all', activeScenario === 'growth' ? 'bg-white text-[#0B1F35] shadow-xs border border-[#CBD5E0] font-bold' : 'text-[#505759] hover:text-[#0B1F35]']"
        >
          Инвестиции (3.5 млн ₽)
        </button>
        <button 
          @click="setScenario('stable')" 
          :class="['px-2.5 py-1 rounded font-medium transition-all hidden md:inline-block', activeScenario === 'stable' ? 'bg-white text-[#0B1F35] shadow-xs border border-[#CBD5E0] font-bold' : 'text-[#505759] hover:text-[#0B1F35]']"
        >
          Норма
        </button>
      </div>

      <div class="flex items-center gap-2 text-xs text-[#505759] bg-[#F8F9FA] px-2.5 py-1 rounded-lg border border-[#E4E6EA]">
        <span
          :class="['w-2 h-2 rounded-full transition-colors', isBackendConnected ? 'bg-[#00A86B]' : 'bg-[#EF3124]']"
          :title="isBackendConnected ? 'API подключено (FastAPI 127.0.0.1:8000)' : 'API офлайн (локальный режим)'"
        ></span>
        <span class="text-[11px] font-medium hidden sm:inline">
          {{ isBackendConnected ? 'API онлайн' : 'API офлайн' }} · {{ lastSyncTime }}
        </span>
        <button
          @click="syncWithBackend"
          :disabled="isLoading"
          class="text-[#505759] hover:text-[#0B1F35] transition-colors p-0.5 rounded hover:bg-[#E4E6EA]"
          title="Синхронизировать с банком"
        >
          <svg :class="['w-3.5 h-3.5', isLoading ? 'animate-spin text-[#EF3124]' : '']" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
        </button>
      </div>

      <button class="relative p-2 rounded-lg text-[#505759] hover:text-[#0B1F35] hover:bg-[#F2F4F7] transition-colors" title="Уведомления">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"/></svg>
        <span class="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-[#EF3124]"></span>
      </button>

      <button @click="activeTab = 'solutions'" class="btn-alfa-primary text-xs py-1.5 px-3 hidden sm:inline-flex">
        + Новое финансирование
      </button>

      <div class="h-6 w-[1px] bg-[#E4E6EA] hidden sm:block"></div>

      <div class="flex items-center gap-2.5 cursor-pointer group" title="ООО «Вектор», ИНН 5401234567, р/с *4821">
        <div class="text-right leading-tight">
          <div class="flex items-center justify-end gap-1.5">
            <span class="text-xs font-bold text-[#0B1F35] tracking-tight group-hover:text-[#EF3124] transition-colors">Алексей Соколов</span>
            <span class="text-[10px] text-[#718096] font-medium hidden sm:inline">Владелец</span>
          </div>
          <div class="text-[11px] text-[#505759] font-num mt-0.5 whitespace-nowrap">
            <span>ООО «Вектор»</span>
            <span class="text-[#D9D9D6] mx-1">|</span>
            <span class="text-[#00A86B] font-bold">{{ isOverdraftActive ? '3 690 000 ₽' : '2 830 000 ₽' }}</span>
          </div>
        </div>
        <div class="w-8 h-8 rounded-lg bg-[#0B1F35] text-white flex items-center justify-center font-bold text-xs shrink-0 shadow-xs group-hover:bg-[#EF3124] transition-colors">
          АС
        </div>
      </div>
    </div>
  </header>
</template>

<style lang="scss" src="@/styles/Header.scss"></style>
