<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeTab,
  balancesData,
  companyData,
  formatMoney,
  feedItems,
  setScenario,
  isLoading
} = useCabinetState()

async function runPitchGapDemo() {
  await setScenario('gap')
}

const headerBalance = computed(() => {
  return formatMoney(Number(balancesData.value.total || 0))
})

const userName = computed(() => {
  const ceo = companyData.value.ceo
  if (!ceo) return 'Алексей'
  const parts = ceo.trim().split(/\s+/)
  return parts.length >= 2 ? parts[1] : parts[0]
})

const userFullName = computed(() => companyData.value.ceo || 'Алексей Соколов')

const userInitials = computed(() => {
  const ceo = companyData.value.ceo
  if (!ceo) return 'АС'
  const parts = ceo.trim().split(/\s+/)
  if (parts.length >= 2) {
    return `${parts[1][0] || ''}${parts[0][0] || ''}`.toUpperCase()
  }
  return ceo.slice(0, 2).toUpperCase()
})

const showNotifications = ref(false)

const notifications = computed(() => {
  if (feedItems.value && feedItems.value.length > 0) {
    return feedItems.value.slice(0, 4)
  }
  return [
    {
      id: 'n-1',
      title: 'Прогноз кассового разрыва',
      desc: 'Ожидается дефицит средств из-за выплат поставщикам',
      timeText: '10:30'
    },
    {
      id: 'n-2',
      title: 'Предодобрен овердрафт «Экспресс»',
      desc: 'Доступен кредитный лимит 860 000 ₽ под 14.5% годовых в 1 клик',
      timeText: '09:15'
    },
    {
      id: 'n-3',
      title: 'Возможность факторинга',
      desc: 'Накладная ООО «Вектор-Снаб» на 750 000 ₽ доступна к уступке',
      timeText: 'Вчера'
    }
  ]
})

function openAllEvents() {
  activeTab.value = 'feed'
  showNotifications.value = false
}

function handleNotificationClick(_item: any) {
  activeTab.value = 'feed'
  showNotifications.value = false
}

function handleDocumentClick(e: MouseEvent) {
  const target = e.target as HTMLElement
  if (!target.closest('.notification-container')) {
    showNotifications.value = false
  }
}

onMounted(() => {
  window.addEventListener('click', handleDocumentClick)
})

onBeforeUnmount(() => {
  window.removeEventListener('click', handleDocumentClick)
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

      <div class="title-group hidden sm:block">
        <h1 class="main-heading">Добрый день, {{ userName }}</h1>
      </div>
    </div>

    <div class="flex items-center gap-3 sm:gap-4 shrink-0">
      <div class="header-demo-scenarios hidden md:flex items-center gap-1.5" role="group" aria-label="Демо-сценарии">
        <button
          type="button"
          class="header-demo-btn header-demo-btn--gap"
          :disabled="isLoading"
          title="Сброс к кассовому разрыву −860к ₽"
          @click="runPitchGapDemo"
        >
          Разрыв (−860к)
        </button>
        <button
          type="button"
          class="header-demo-btn"
          :disabled="isLoading"
          @click="setScenario('stable')"
        >
          Норма
        </button>
        <button
          type="button"
          class="header-demo-btn"
          :disabled="isLoading"
          @click="setScenario('growth')"
        >
          Инвестиции
        </button>
      </div>

      <button @click="activeTab = 'solutions'" class="btn-alfa-accent hidden sm:inline-flex header-cta-btn">
        + Новое финансирование
      </button>

      <div class="h-6 w-[1px] bg-[#E7E8EB] hidden sm:block"></div>

      <div class="notification-container relative">
        <button
          class="notification-btn"
          title="Уведомления"
          @click.stop="showNotifications = !showNotifications"
        >
          <svg class="w-4 h-4 text-[#5F5F66]" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"/></svg>
          <span class="notification-badge"></span>
        </button>

        <div v-if="showNotifications" class="notification-dropdown" @click.stop>
          <div class="notification-dropdown__header">
            <span class="title">Уведомления</span>
            <span class="count">{{ notifications.length }} новых</span>
          </div>
          <div class="notification-dropdown__list">
            <div
              v-for="item in notifications"
              :key="item.id"
              class="notification-item"
              @click="handleNotificationClick(item)"
            >
              <div class="item-title">{{ item.title }}</div>
              <div class="item-desc">{{ item.desc }}</div>
              <div class="item-time">{{ item.timeText }}</div>
            </div>
          </div>
          <div class="notification-dropdown__footer">
            <button @click="openAllEvents" class="footer-btn">
              Открыть все события →
            </button>
          </div>
        </div>
      </div>

      <button
        type="button"
        class="user-profile"
        :title="`Профиль организации: ${companyData.name || ''}, ИНН ${companyData.inn || ''}`"
        @click="activeTab = 'profile'"
      >
        <div class="user-info">
          <div class="flex items-center justify-end gap-1.5">
            <span class="user-name">{{ userFullName }}</span>
            <span class="user-role">Владелец</span>
          </div>
          <div class="user-account">
            <span>{{ companyData.name || 'Компания' }}</span>
            <span class="account-divider">|</span>
            <span class="account-balance">{{ headerBalance }}</span>
          </div>
        </div>
        <div class="avatar">
          {{ userInitials }}
        </div>
      </button>
    </div>
  </header>
</template>

<style lang="scss" src="@/styles/Header.scss"></style>
