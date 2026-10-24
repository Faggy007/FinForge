<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const { companyData } = useCabinetState()

const letter = computed(() => {
  const name = companyData.value.name || 'С'
  const match = name.match(/[А-ЯA-Z]/)
  return match?.[0] || 'С'
})

const industry = computed(() => {
  const raw = companyData.value.industry
  if (!raw) return 'Деятельность ресторанов и кафе'
  if (typeof raw === 'string') return raw
  return raw.name || raw.title || 'Деятельность ресторанов и кафе'
})
</script>

<template>
  <div class="company-strip">
    <div class="company-strip__inner">
      <div class="company-badge">
        <span class="avatar-letter">{{ letter }}</span>
        <div>
          <span class="company-title">{{ companyData.name || 'ООО «Северная чашка»' }}</span>
        </div>
      </div>
      <div class="company-meta">
        <span>ИНН {{ companyData.inn || '5401234567' }}</span>
        <span class="dot-sep">|</span>
        <span>р/с {{ companyData.accountNumber || '40702810900000004821' }} в {{ companyData.bankName || 'Альфа-Банке' }}</span>
        <span class="dot-sep">|</span>
        <span>{{ industry }}</span>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/CompanyStrip.scss"></style>
