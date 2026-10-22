<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const { companyData } = useCabinetState()

const letter = computed(() => {
  const name = companyData.value.name || 'В'
  const match = name.match(/[А-ЯA-Z]/)
  return match?.[0] || 'В'
})

const industry = computed(() => {
  const raw = companyData.value.industry
  if (!raw) return 'Производство мебели'
  if (typeof raw === 'string') return raw
  return raw.name || raw.title || 'Производство мебели'
})
</script>

<template>
  <div class="company-strip">
    <div class="company-strip__inner">
      <div class="company-badge">
        <span class="avatar-letter">{{ letter }}</span>
        <div>
          <span class="company-title">{{ companyData.name || 'ООО «Вектор»' }}</span>
        </div>
      </div>
      <div class="company-meta">
        <span>ИНН {{ companyData.inn || '5401234567' }}</span>
        <span class="dot-sep">·</span>
        <span>р/с {{ companyData.accountNumber || '40702810900000004821' }} в {{ companyData.bankName || 'Альфа-Банке' }}</span>
        <span class="dot-sep">·</span>
        <span>{{ industry }}</span>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/CompanyStrip.scss"></style>
