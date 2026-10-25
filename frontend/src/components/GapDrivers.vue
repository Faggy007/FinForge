<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'
import { formatEventDate } from '../utils/formatters'

const { forecastData, formatMoney } = useCabinetState()

const drivers = computed(() => {
  const list = (forecastData.value.drivers || []) as Array<{
    eventId?: string
    date: string
    impact: number
    title: string
  }>
  return [...list].sort((a, b) => Math.abs(b.impact) - Math.abs(a.impact)).slice(0, 5)
})

const hasGap = computed(() => Number(forecastData.value.minimumBalance ?? 0) < 0)
</script>

<template>
  <section v-if="hasGap && drivers.length" class="gap-drivers" aria-label="Причины кассового разрыва">
    <header class="gap-drivers__header">
      <h3 class="gap-drivers__title font-heading">Почему возникает разрыв</h3>
      <p class="gap-drivers__subtitle">Крупнейшие драйверы прогноза на горизонте — не «чёрный ящик», а конкретные операции.</p>
    </header>
    <ul class="gap-drivers__list">
      <li
        v-for="driver in drivers"
        :key="driver.eventId || `${driver.date}-${driver.title}`"
        class="gap-drivers__item"
      >
        <span
          :class="['gap-drivers__dot', driver.impact < 0 ? 'is-out' : 'is-in']"
          aria-hidden="true"
        />
        <div class="gap-drivers__body">
          <div class="gap-drivers__name">{{ driver.title }}</div>
          <div class="gap-drivers__meta">{{ formatEventDate(driver.date) || driver.date }}</div>
        </div>
        <div :class="['gap-drivers__amount font-num', driver.impact < 0 ? 'is-out' : 'is-in']">
          {{ driver.impact < 0 ? '−' : '+' }}{{ formatMoney(Math.abs(driver.impact)) }}
        </div>
      </li>
    </ul>
  </section>
</template>

<style lang="scss" src="@/styles/GapDrivers.scss"></style>
