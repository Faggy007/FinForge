<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from './composables/useCabinetState'
import type { Tab } from './types'

import Sidebar from './components/Sidebar.vue'
import Header from './components/Header.vue'
import CompanyStrip from './components/CompanyStrip.vue'
import ProactiveBanner from './components/ProactiveBanner.vue'

import RadarView from './views/RadarView.vue'
import SolutionsView from './views/SolutionsView.vue'
import ApplicationView from './views/ApplicationView.vue'
import ConveyorView from './views/ConveyorView.vue'
import FeedView from './views/FeedView.vue'

import ExpressSignModal from './components/ExpressSignModal.vue'
import AdjustModal from './components/AdjustModal.vue'
import EventDialogModal from './components/EventDialogModal.vue'
import Toast from './components/Toast.vue'

const { activeTab } = useCabinetState()

const currentView = computed(() => {
  switch (activeTab.value) {
    case 'solutions':
      return SolutionsView
    case 'application':
      return ApplicationView
    case 'conveyor':
      return ConveyorView
    case 'feed':
      return FeedView
    case 'radar':
    default:
      return RadarView
  }
})

function setTab(tab: Tab) {
  activeTab.value = tab
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
</script>

<template>
  <div class="min-h-screen flex bg-[#F2F4F7] text-[#0B1F35] font-sans antialiased">
    <Sidebar />

    <div class="main-content-layout flex-1 lg:ml-[260px] min-h-screen flex flex-col min-w-0">
      <Header />

      <div class="lg:hidden border-b border-[#E4E6EA] px-4 bg-white overflow-x-auto no-scrollbar">
        <nav class="flex items-center space-x-1 py-1 text-xs">
          <button
            @click="setTab('radar')"
            :class="['px-2.5 py-1.5 whitespace-nowrap transition-colors', activeTab === 'radar' ? 'font-bold text-[#0B1F35] border-b-2 border-[#EF3124]' : 'font-medium text-[#505759]']"
          >
            Радар
          </button>
          <button
            @click="setTab('solutions')"
            :class="['px-2.5 py-1.5 whitespace-nowrap transition-colors', activeTab === 'solutions' ? 'font-bold text-[#0B1F35] border-b-2 border-[#EF3124]' : 'font-medium text-[#505759]']"
          >
            Решения
          </button>
          <button
            @click="setTab('application')"
            :class="['px-2.5 py-1.5 whitespace-nowrap transition-colors', activeTab === 'application' ? 'font-bold text-[#0B1F35] border-b-2 border-[#EF3124]' : 'font-medium text-[#505759]']"
          >
            Заявка
          </button>
          <button
            @click="setTab('conveyor')"
            :class="['px-2.5 py-1.5 whitespace-nowrap transition-colors', activeTab === 'conveyor' ? 'font-bold text-[#0B1F35] border-b-2 border-[#EF3124]' : 'font-medium text-[#505759]']"
          >
            Скоркарта
          </button>
          <button
            @click="setTab('feed')"
            :class="['px-2.5 py-1.5 whitespace-nowrap transition-colors', activeTab === 'feed' ? 'font-bold text-[#0B1F35] border-b-2 border-[#EF3124]' : 'font-medium text-[#505759]']"
          >
            События
          </button>
        </nav>
      </div>

      <main class="flex-1 max-w-[1520px] w-full mx-auto px-4 sm:px-6 py-5 space-y-5">
        <CompanyStrip />
        <ProactiveBanner />
        <component :is="currentView" />
      </main>
    </div>

    <ExpressSignModal />
    <AdjustModal />
    <EventDialogModal />
    <Toast />
  </div>
</template>

<style lang="scss" src="@/styles/App.scss"></style>
