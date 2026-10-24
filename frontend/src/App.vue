<script setup lang="ts">
import { computed, defineAsyncComponent } from 'vue'
import { useCabinetState } from './composables/useCabinetState'
import type { Tab, NavTabItem } from './types'

import Sidebar from './components/Sidebar.vue'
import Header from './components/Header.vue'
import ProactiveBanner from './components/ProactiveBanner.vue'
import RadarView from './views/RadarView.vue'
import Toast from './components/Toast.vue'

const TransactionsView = defineAsyncComponent(() => import('./views/TransactionsView.vue'))
const SolutionsView = defineAsyncComponent(() => import('./views/FinancingOptionsView.vue'))
const ApplicationView = defineAsyncComponent(() => import('./views/ApplicationView.vue'))
const ConveyorView = defineAsyncComponent(() => import('./views/ConveyorView.vue'))
const FeedView = defineAsyncComponent(() => import('./views/FeedView.vue'))
const ProfileView = defineAsyncComponent(() => import('./views/ProfileView.vue'))

const ExpressSignModal = defineAsyncComponent(() => import('./components/ExpressSignModal.vue'))
const AdjustModal = defineAsyncComponent(() => import('./components/AdjustModal.vue'))
const EventDialogModal = defineAsyncComponent(() => import('./components/EventDialogModal.vue'))
const SimulationModal = defineAsyncComponent(() => import('./components/SimulationModal.vue'))

const navTabs: readonly NavTabItem[] = [
  { id: 'radar', label: 'Радар' },
  { id: 'transactions', label: 'Операции' },
  { id: 'simulation', label: 'Симуляция' },
  { id: 'solutions', label: 'Решения' },
  { id: 'application', label: 'Заявка' },
  { id: 'conveyor', label: 'Скоркарта' },
  { id: 'feed', label: 'События' },
  { id: 'profile', label: 'Профиль' },
]

const { activeTab, showExpressModal, showAdjustModal, showEventDialog } = useCabinetState()

const currentView = computed(() => {
  switch (activeTab.value) {
    case 'transactions':
      return TransactionsView
    case 'solutions':
      return SolutionsView
    case 'application':
      return ApplicationView
    case 'conveyor':
      return ConveyorView
    case 'feed':
      return FeedView
    case 'profile':
      return ProfileView
    case 'radar':
    default:
      return RadarView
  }
})

const showBanner = computed(() => activeTab.value !== 'profile')

function setTab(tab: Tab) {
  activeTab.value = tab
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
</script>

<template>
  <div class="fin-app">
    <Sidebar />

    <div class="fin-app__body">
      <Header />

      <div class="lg:hidden fin-app__subnav">
        <nav class="fin-app__subnav-inner">
          <button
            v-for="t in navTabs"
            :key="t.id"
            @click="setTab(t.id)"
            :class="['fin-app__subnav-tab', activeTab === t.id && 'fin-app__subnav-tab--active']"
          >
            {{ t.label }}
          </button>
        </nav>
      </div>

      <main class="fin-app__main">
        <ProactiveBanner v-if="showBanner" />
        <component :is="currentView" />
      </main>
    </div>

    <ExpressSignModal v-if="showExpressModal" />
    <AdjustModal v-if="showAdjustModal" />
    <EventDialogModal v-if="showEventDialog" />
    <SimulationModal v-if="activeTab === 'simulation'" />
    <Toast />
  </div>
</template>

<style lang="scss" src="@/styles/App.scss"></style>
