<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from './composables/useCabinetState'
import type { Tab } from './types'

import Sidebar from './components/Sidebar.vue'
import Header from './components/Header.vue'
import ProactiveBanner from './components/ProactiveBanner.vue'

import RadarView from './views/RadarView.vue'
import TransactionsView from './views/TransactionsView.vue'
import SolutionsView from './views/FinancingOptionsView.vue'
import ApplicationView from './views/ApplicationView.vue'
import ConveyorView from './views/ConveyorView.vue'
import FeedView from './views/FeedView.vue'
import ProfileView from './views/ProfileView.vue'

import ExpressSignModal from './components/ExpressSignModal.vue'
import AdjustModal from './components/AdjustModal.vue'
import EventDialogModal from './components/EventDialogModal.vue'
import Toast from './components/Toast.vue'
import SimulationModal from './components/SimulationModal.vue'

const { activeTab } = useCabinetState()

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
            @click="setTab('radar')"
            :class="['fin-app__subnav-tab', activeTab === 'radar' && 'fin-app__subnav-tab--active']"
          >
            Радар
          </button>
          <button
            @click="setTab('transactions')"
            :class="['fin-app__subnav-tab', activeTab === 'transactions' && 'fin-app__subnav-tab--active']"
          >
            Операции
          </button>
          <button
            @click="setTab('simulation')"
            :class="['fin-app__subnav-tab', activeTab === 'simulation' && 'fin-app__subnav-tab--active']"
          >
            Симуляция
          </button>
          <button
            @click="setTab('solutions')"
            :class="['fin-app__subnav-tab', activeTab === 'solutions' && 'fin-app__subnav-tab--active']"
          >
            Решения
          </button>
          <button
            @click="setTab('application')"
            :class="['fin-app__subnav-tab', activeTab === 'application' && 'fin-app__subnav-tab--active']"
          >
            Заявка
          </button>
          <button
            @click="setTab('conveyor')"
            :class="['fin-app__subnav-tab', activeTab === 'conveyor' && 'fin-app__subnav-tab--active']"
          >
            Скоркарта
          </button>
          <button
            @click="setTab('feed')"
            :class="['fin-app__subnav-tab', activeTab === 'feed' && 'fin-app__subnav-tab--active']"
          >
            События
          </button>
          <button
            @click="setTab('profile')"
            :class="['fin-app__subnav-tab', activeTab === 'profile' && 'fin-app__subnav-tab--active']"
          >
            Профиль
          </button>
        </nav>
      </div>

      <main class="fin-app__main">
        <ProactiveBanner v-if="showBanner" />
        <component :is="currentView" />
      </main>
    </div>

    <ExpressSignModal />
    <AdjustModal />
    <EventDialogModal />
    <SimulationModal v-if="activeTab === 'simulation'" />
    <Toast />
  </div>
</template>

<style lang="scss" src="@/styles/App.scss"></style>
