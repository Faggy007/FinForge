<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'
import type { Tab } from '../types'

const { activeTab, activeApplication, feedItems } = useCabinetState()

const scoreBadge = computed(() => {
  const score = activeApplication.value?.score || activeApplication.value?.scoring?.score
  return score ? String(score) : '842'
})

const feedBadge = computed(() => Math.max(feedItems.value.length, 2))

function setTab(tab: Tab) {
  activeTab.value = tab
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
</script>

<template>
  <aside class="sidebar select-none">
    <div class="sidebar-logo-card">
      <div class="logo-badge" title="Альфа-Банк">
        <svg class="w-5 h-5 text-white" viewBox="0 0 24 24" fill="currentColor">
          <path fill-rule="evenodd" clip-rule="evenodd" d="M11.9829 5.01168L10.1399 10.4906H13.7919L12.0511 5.01168H11.9829ZM12.1194 2C13.599 2 14.0308 2.88273 14.4054 4.00026L18.28 15.56H15.413L14.5427 12.8118H9.35483L8.41625 15.56H5.71997L9.7858 4.00026C10.1803 2.8791 10.6398 2 12.1194 2ZM5.5 19H18.5V22H5.5V19Z" />
        </svg>
      </div>
      <div>
        <div class="brand-title">Альфа-Бизнес</div>
        <div class="brand-subtitle">Кабинет ФинДиректора</div>
      </div>
    </div>

    <nav class="sidebar-nav">
      <div class="nav-section-title">
        Управление
      </div>

      <button @click="setTab('radar')" :class="['sidebar-nav-btn', activeTab === 'radar' && 'tab-active']">
        <span class="flex items-center gap-3">
          <svg class="w-4 h-4 shrink-0 text-current" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="3" y="3" width="7" height="9" rx="1.5"/>
            <rect x="14" y="3" width="7" height="5" rx="1.5"/>
            <rect x="14" y="12" width="7" height="9" rx="1.5"/>
            <rect x="3" y="16" width="7" height="5" rx="1.5"/>
          </svg>
          <span>Радар ликвидности</span>
        </span>
      </button>

      <button @click="setTab('transactions')" :class="['sidebar-nav-btn', activeTab === 'transactions' && 'tab-active']">
        <span class="flex items-center gap-3">
          <svg class="w-4 h-4 shrink-0 text-current" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M3 6h18M3 12h18M3 18h18"/>
            <path d="M7 3v6M17 9v6M7 15v6"/>
          </svg>
          <span>Все операции</span>
        </span>
      </button>

      <button @click="setTab('simulation')" :class="['sidebar-nav-btn', activeTab === 'simulation' && 'tab-active']">
        <span class="flex items-center gap-3">
          <svg class="w-4 h-4 shrink-0 text-current" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9 3h6M10 3v5l-5 9a2 2 0 0 0 1.7 3h10.6a2 2 0 0 0 1.7-3l-5-9V3"/>
            <path d="M7 15h10"/>
          </svg>
          <span>Симуляция</span>
        </span>
        <span class="badge-num badge-num--red">DEMO</span>
      </button>

      <button @click="setTab('solutions')" :class="['sidebar-nav-btn', activeTab === 'solutions' && 'tab-active']">
        <span class="flex items-center gap-3">
          <svg class="w-4 h-4 shrink-0 text-current" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="9"/>
            <path d="M12 7v10M9 9h4.5a2 2 0 0 1 0 4H9"/>
          </svg>
          <span>Финансирование</span>
        </span>
      </button>

      <button @click="setTab('application')" :class="['sidebar-nav-btn', activeTab === 'application' && 'tab-active']">
        <span class="flex items-center gap-3">
          <svg class="w-4 h-4 shrink-0 text-current" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
            <polyline points="14 2 14 8 20 8"/>
            <line x1="16" y1="13" x2="8" y2="13"/>
            <line x1="16" y1="17" x2="8" y2="17"/>
            <polyline points="10 9 9 9 8 9"/>
          </svg>
          <span>Онлайн-заявка</span>
        </span>
      </button>

      <button @click="setTab('conveyor')" :class="['sidebar-nav-btn', activeTab === 'conveyor' && 'tab-active']">
        <span class="flex items-center gap-3">
          <svg class="w-4 h-4 shrink-0 text-current" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>
          </svg>
          <span>Скоринг и конвейер</span>
        </span>
        <span class="badge-num badge-num--green">{{ scoreBadge }}</span>
      </button>

      <button @click="setTab('feed')" :class="['sidebar-nav-btn', activeTab === 'feed' && 'tab-active']">
        <span class="flex items-center gap-3">
          <svg class="w-4 h-4 shrink-0 text-current" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/>
            <path d="M13.73 21a2 2 0 0 1-3.46 0"/>
          </svg>
          <span>Лента событий</span>
        </span>
        <span class="badge-num badge-num--red">{{ feedBadge }}</span>
      </button>

      <div class="nav-tools-divider">
        <div class="nav-section-title">
          Настройки
        </div>

        <button @click="setTab('profile')" :class="['sidebar-nav-btn', activeTab === 'profile' && 'tab-active']">
          <span class="flex items-center gap-3">
            <svg class="w-4 h-4 shrink-0 text-current" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
              <circle cx="12" cy="7" r="4"/>
            </svg>
            <span>Профиль и данные</span>
          </span>
        </button>
      </div>
    </nav>
  </aside>
</template>

<style lang="scss" src="@/styles/Sidebar.scss"></style>
