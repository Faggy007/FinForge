<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeScenario,
  setScenario,
  activeTab,
  isOverdraftActive,
  balancesData,
  companyData,
  overdraftAmount,
  formatMoney
} = useCabinetState()

const headerBalance = computed(() => {
  const base = Number(balancesData.value.total || 0)
  return formatMoney(isOverdraftActive.value ? base + overdraftAmount.value : base)
})
</script>

<template>
  <header class="header-container">
    <div class="flex items-center gap-3">
      <div class="brand-mobile">
        <div class="brand-logo" title="Альфа-Банк">
          <svg class="w-4 h-4 text-white" viewBox="0 0 24 24" fill="currentColor">
            <path fill-rule="evenodd" clip-rule="evenodd" d="M11.9829 5.01168L10.1399 10.4906H13.7919L12.0511 5.01168H11.9829ZM12.1194 2C13.599 2 14.0308 2.88273 14.4054 4.00026L18.28 15.56H15.413L14.5427 12.8118H9.35483L8.41625 15.56H5.71997L9.7858 4.00026C10.1803 2.8791 10.6398 2 12.1194 2ZM5.5 19H18.5V22H5.5V19Z" />
          </svg>
        </div>
      </div>

      <div class="title-group">
        <h1 class="main-heading">Добрый день, Алексей</h1>
      </div>
    </div>

    <div class="flex items-center gap-3 sm:gap-4 shrink-0">
      <div class="scenario-switcher">
        <span class="scenario-label">Сценарий:</span>
        <button 
          @click="setScenario('gap')" 
          :class="['scenario-btn', activeScenario === 'gap' && 'active']"
          title="Сбросить демо и снова показать кассовый разрыв"
        >
          Разрыв <span class="hidden 2xl:inline">(-860к ₽)</span>
        </button>
        <button 
          @click="setScenario('growth')" 
          :class="['scenario-btn', activeScenario === 'growth' && 'active']"
        >
          Инвестиции <span class="hidden 2xl:inline">(3.5 млн ₽)</span>
        </button>
        <button 
          @click="setScenario('stable')" 
          :class="['scenario-btn', activeScenario === 'stable' && 'active']"
        >
          Норма
        </button>
      </div>

      <button class="notification-btn" title="Уведомления">
        <svg class="w-4 h-4 text-[#5F5F66]" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"/></svg>
        <span class="notification-badge"></span>
      </button>

      <button @click="activeTab = 'solutions'" class="btn-alfa-accent text-xs py-2 px-3.5 hidden sm:inline-flex min-h-[36px]">
        + Новое финансирование
      </button>

      <div class="h-6 w-[1px] bg-[#E7E8EB] hidden sm:block"></div>

      <button
        type="button"
        class="user-profile"
        :title="`Профиль организации: ${companyData.name || ''}, ИНН ${companyData.inn || ''}`"
        @click="activeTab = 'profile'"
      >
        <div class="user-info">
          <div class="flex items-center justify-end gap-1.5">
            <span class="user-name">Алексей Соколов</span>
            <span class="user-role hidden sm:inline">Владелец</span>
          </div>
          <div class="user-account">
            <span>{{ companyData.name || 'Компания' }}</span>
            <span class="account-divider">|</span>
            <span class="account-balance">{{ headerBalance }}</span>
          </div>
        </div>
        <div class="avatar">
          АС
        </div>
      </button>
    </div>
  </header>
</template>

<style lang="scss" src="@/styles/Header.scss"></style>
