<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { activeTab } = useCabinetState()
</script>

<template>
  <div class="recent-events-card">
    <div class="header">
      <h3 class="title">
        События
      </h3>
      <button @click="activeTab = 'feed'" class="link-all">
        Все (4) →
      </button>
    </div>

    <div class="events-list">
      <div class="event-row">
        <div>
          <div class="event-title event-title--alert">Кассовый разрыв 03.11</div>
          <div class="event-sub">Дефицит 860 000 ₽</div>
        </div>
        <span class="event-time">09:15</span>
      </div>
      <div class="event-row">
        <div>
          <div class="event-title">Перенос накладной</div>
          <div class="event-sub">ООО «Вектор-Снаб» (+750к ₽)</div>
        </div>
        <span class="event-time">Вчера</span>
      </div>
      <div class="event-row">
        <div>
          <div class="event-title">Списание ЕНП (налоги)</div>
          <div class="event-sub">ЕНП 420 000 ₽</div>
        </div>
        <span class="event-time">19 окт</span>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/RecentEvents.scss"></style>
