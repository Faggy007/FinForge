<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const { activeApplication, overdraftAmount, activeTab, isOverdraftActive } = useCabinetState()

const status = computed(() => String(activeApplication.value?.status || (isOverdraftActive.value ? 'ISSUED' : '')))
const productName = computed(() => activeApplication.value?.productName || activeApplication.value?.product?.name || 'Овердрафт «Экспресс»')
const amount = computed(() => {
  const offer = activeApplication.value?.offer
  return Number(offer?.approvedAmount || activeApplication.value?.requestedAmount || overdraftAmount.value)
})
const termLabel = computed(() => {
  const days = activeApplication.value?.termDays || activeApplication.value?.offer?.termDays
  if (days) return `${days} дней`
  const months = activeApplication.value?.termMonths || activeApplication.value?.offer?.termMonths
  if (months) return `${months} мес.`
  return '14 дней'
})

const statusLabel = computed(() => {
  switch (status.value) {
    case 'DRAFT': return 'Черновик'
    case 'SUBMITTED':
    case 'IN_REVIEW': return 'На рассмотрении'
    case 'APPROVED':
    case 'APPROVED_WITH_CHANGES': return 'Одобрено'
    case 'ISSUED': return 'Выдано'
    case 'REJECTED': return 'Отказ'
    default: return 'Нет активной заявки'
  }
})

const steps = computed(() => {
  const s = status.value
  const issued = s === 'ISSUED' || isOverdraftActive.value
  const approved = ['APPROVED', 'APPROVED_WITH_CHANGES', 'ISSUED'].includes(s) || issued
  const review = ['SUBMITTED', 'IN_REVIEW', 'APPROVED', 'APPROVED_WITH_CHANGES', 'ISSUED', 'REJECTED'].includes(s) || approved
  const drafted = !!activeApplication.value || review
  return [
    { label: 'Заявка', state: drafted ? 'done' : 'pending' },
    { label: 'Проверка', state: review ? 'done' : drafted ? 'current' : 'pending' },
    { label: 'Решение', state: approved ? 'done' : review ? 'current' : 'pending' },
    { label: 'Выдача', state: issued ? 'done' : approved ? 'current' : 'pending' }
  ]
})

const hint = computed(() => {
  if (status.value === 'ISSUED' || isOverdraftActive.value) {
    return { title: 'Лимит открыт', text: 'Средства доступны на расчётном счёте' }
  }
  if (['APPROVED', 'APPROVED_WITH_CHANGES'].includes(status.value)) {
    return { title: 'Ожидает подписания', text: 'Подпишите оферту кодом из СМС' }
  }
  if (['SUBMITTED', 'IN_REVIEW'].includes(status.value)) {
    return { title: 'Решение ожидается сегодня', text: 'Дополнительных документов не требуется' }
  }
  if (status.value === 'REJECTED') {
    return { title: 'Заявка отклонена', text: activeApplication.value?.statusMessage || 'Выберите другой продукт' }
  }
  return { title: 'Заявок пока нет', text: 'Оформите овердрафт из раздела финансирования' }
})

function openConveyor() {
  activeTab.value = activeApplication.value ? 'conveyor' : 'solutions'
}
</script>

<template>
  <button type="button" class="active-application-card text-left w-full" id="applications" @click="openConveyor">
    <div class="card-top">
      <div>
        <h3 class="card-title font-heading">
          Активная заявка
        </h3>
        <div class="text-[10px] text-[#5F5F66]">{{ productName }}</div>
      </div>
      <span class="text-[10px] font-bold text-amber-700 bg-amber-50 border border-amber-200 px-1.5 py-0.5 rounded">
        {{ statusLabel }}
      </span>
    </div>

    <div class="mt-2.5 flex items-baseline justify-between font-num">
      <strong class="text-lg font-black text-[#121213]">{{ amount.toLocaleString('ru-RU') }} ₽</strong>
      <span class="text-xs text-[#5F5F66]">на {{ termLabel }}</span>
    </div>

    <div class="steps">
      <template v-for="(step, idx) in steps" :key="step.label">
        <div :class="step.state">
          <i>{{ step.state === 'done' ? '✓' : idx + 1 }}</i>
          <span>{{ step.label }}</span>
        </div>
        <b v-if="idx < steps.length - 1"></b>
      </template>
    </div>

    <div class="p-2.5 bg-[#F8F9FA] rounded-lg border border-[#E7E8EB] text-[11px] text-[#5F5F66] flex items-center gap-2.5 mt-3">
      <span class="text-base">{{ status === 'ISSUED' || isOverdraftActive ? '✓' : '⏳' }}</span>
      <div>
        <strong class="text-[#121213] block">{{ hint.title }}</strong>
        <span>{{ hint.text }}</span>
      </div>
    </div>
  </button>
</template>

<style lang="scss" src="@/styles/ActiveApplication.scss"></style>
