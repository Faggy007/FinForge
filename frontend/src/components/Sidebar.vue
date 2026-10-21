<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'
import type { Tab } from '../types'

const { activeTab } = useCabinetState()

function setTab(tab: Tab) {
  activeTab.value = tab
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function scrollToSection(id: string) {
  activeTab.value = 'radar'
  setTimeout(() => {
    const el = document.getElementById(id)
    if (el) el.scrollIntoView({ behavior: 'smooth' })
  }, 100)
}
</script>

<template>
  <aside class="sidebar select-none">
    <a href="#" class="flex items-center gap-2.5 px-2 py-1 mb-6 group">
      <div class="w-8 h-8 rounded-lg bg-[#EF3124] text-white flex flex-col items-center justify-center font-bold tracking-tight shrink-0 shadow-xs">
        <span class="text-base font-black leading-none" style="font-family: 'Styrene A', 'Styrene UI', sans-serif;">А</span>
        <span class="w-3.5 h-[2px] bg-white mt-[1px] rounded-full"></span>
      </div>
      <div class="flex items-center gap-1.5 whitespace-nowrap">
        <span class="font-black text-sm tracking-tight text-white">АЛЬФА-БАНК</span>
        <span class="text-[11px] font-black tracking-widest text-[#EF3124] uppercase ml-0.5">БИЗНЕС</span>
      </div>
    </a>

    <nav class="space-y-1 flex-1">
      <div class="text-[10px] font-bold uppercase tracking-wider text-[#718096] px-3 mb-2">Навигация</div>

      <button @click="setTab('radar')" :class="['sidebar-nav-btn', activeTab === 'radar' && 'tab-active']">
        <span class="flex items-center gap-2.5">
          <span class="w-4 text-center font-bold">⌂</span>
          <span>Радар ликвидности</span>
        </span>
      </button>

      <button @click="setTab('solutions')" :class="['sidebar-nav-btn', activeTab === 'solutions' && 'tab-active']">
        <span class="flex items-center gap-2.5">
          <span class="w-4 text-center font-bold">₽</span>
          <span>Подбор решений</span>
        </span>
      </button>

      <button @click="setTab('application')" :class="['sidebar-nav-btn', activeTab === 'application' && 'tab-active']">
        <span class="flex items-center gap-2.5">
          <span class="w-4 text-center font-bold">↗</span>
          <span>Онлайн-заявка</span>
        </span>
      </button>

      <button @click="setTab('conveyor')" :class="['sidebar-nav-btn', activeTab === 'conveyor' && 'tab-active']">
        <span class="flex items-center gap-2.5">
          <span class="w-4 text-center font-bold">◫</span>
          <span>Конвейер и Скоркарта</span>
        </span>
        <span class="font-num text-xs font-bold text-[#00A86B]">842</span>
      </button>

      <button @click="setTab('feed')" :class="['sidebar-nav-btn', activeTab === 'feed' && 'tab-active']">
        <span class="flex items-center gap-2.5">
          <span class="w-4 text-center font-bold">⌁</span>
          <span>Лента событий</span>
        </span>
        <span class="font-num text-xs font-bold text-[#EF3124]">4</span>
      </button>

      <div class="pt-3 pb-1 border-t border-[#1E344D] mt-3">
        <div class="text-[10px] font-bold uppercase tracking-wider text-[#718096] px-3 mb-2">Инструменты</div>
        
        <button @click="scrollToSection('calendar')" class="sidebar-nav-btn">
          <span class="flex items-center gap-2.5">
            <span class="w-4 text-center font-bold">▦</span>
            <span>Платёжный календарь</span>
          </span>
        </button>

        <button @click="scrollToSection('analytics')" class="sidebar-nav-btn">
          <span class="flex items-center gap-2.5">
            <span class="w-4 text-center font-bold">▥</span>
            <span>Динамика потоков</span>
          </span>
        </button>
      </div>
    </nav>
  </aside>
</template>

<style lang="scss" src="@/styles/Sidebar.scss"></style>
