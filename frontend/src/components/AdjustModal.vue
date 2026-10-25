<script setup lang="ts">
import { ref, watch } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  showAdjustModal,
  payments,
  adjustingEventId,
  saveAdjustedEvent,
  toast
} = useCabinetState()

const counterparty = ref('ООО «Вектор-Снаб»')
const amount = ref('750000')
const date = ref('2026-11-08')
const documentBase = ref('Договор поставки № 104 с графиком')
const obligationType = ref('plan')
const saving = ref(false)

function parseUiDate(raw: string): string {
  if (!raw) return '2026-11-08'
  if (raw.includes('-') && raw.length >= 10) return raw.slice(0, 10)
  const months: Record<string, string> = {
    янв: '01', фев: '02', мар: '03', апр: '04', май: '05', июн: '06',
    июл: '07', авг: '08', сен: '09', окт: '10', ноя: '11', дек: '12'
  }
  const parts = raw.trim().split(/\s+/)
  if (parts.length >= 2) {
    const day = parts[0].padStart(2, '0')
    const mon = months[parts[1].slice(0, 3).toLowerCase()] || '11'
    return `2026-${mon}-${day}`
  }
  return '2026-11-08'
}

watch(showAdjustModal, (open) => {
  if (!open) return
  const event = payments.value.find((p) => p.id === adjustingEventId.value) ||
    payments.value.find((p) => p.canFactor) ||
    payments.value[0]
  if (!event) return
  counterparty.value = event.name
  amount.value = String(Math.abs(event.amount))
  date.value = parseUiDate(String(event.date || ''))
})

async function saveAndRecalc() {
  const parsedAmount = Number(String(amount.value).replace(/[^\d]/g, ''))
  if (!parsedAmount || !date.value) {
    toast('Укажите сумму и дату')
    return
  }
  saving.value = true
  try {
    await saveAdjustedEvent({
      title: counterparty.value,
      amount: parsedAmount,
      date: date.value,
      requirement: obligationType.value === 'mandatory' ? 'MANDATORY' : 'PLANNED'
    })
  } catch {
    toast('Не удалось сохранить изменение события')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div
    v-if="showAdjustModal"
    class="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4 animate-in fade-in duration-150 backdrop-blur-[2px]"
  >
    <div class="alfa-card max-w-md w-full p-6 shadow-xl">
      <div class="flex items-center justify-between pb-3 border-b border-[#E7E8EB]">
        <h3 class="text-sm font-medium text-[#121213] font-heading">
          Скорректировать событие платежа
        </h3>
        <button @click="showAdjustModal = false" class="text-[#5F5F66] hover:text-[#121213] p-1 rounded-md" aria-label="Закрыть">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <div class="space-y-3.5 mt-4 text-xs">
        <div>
          <label class="font-medium text-[#5F5F66] block mb-1">Контрагент / Операция:</label>
          <input type="text" v-model="counterparty" class="input-alfa w-full font-medium" />
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="font-medium text-[#5F5F66] block mb-1">Сумма (₽):</label>
            <input type="text" v-model="amount" class="input-alfa w-full font-num font-semibold" />
          </div>
          <div>
            <label class="font-medium text-[#5F5F66] block mb-1">Ожидаемая дата:</label>
            <input type="date" v-model="date" class="input-alfa w-full font-num" />
          </div>
        </div>

        <div>
          <label class="font-medium text-[#5F5F66] block mb-1">Основание документа:</label>
          <select v-model="documentBase" class="input-alfa w-full">
            <option>Договор поставки № 104 с графиком</option>
            <option>Выставленный счёт на оплату</option>
            <option>Акт выполненных работ (УПД)</option>
            <option>Заявка покупателя</option>
            <option>Ручной план руководителя</option>
          </select>
        </div>

        <div>
          <label class="font-medium text-[#5F5F66] block mb-1">Характер операции:</label>
          <select v-model="obligationType" class="input-alfa w-full">
            <option value="plan">Плановое (переносимое)</option>
            <option value="mandatory">Обязательное (фиксированный срок)</option>
          </select>
        </div>
      </div>

      <div class="mt-6 flex justify-end gap-2.5 pt-4 border-t border-[#E7E8EB]">
        <button @click="showAdjustModal = false" class="btn-alfa-secondary text-xs">Отмена</button>
        <button @click="saveAndRecalc" class="btn-alfa-primary text-xs" :disabled="saving">
          {{ saving ? 'Сохранение' : 'Пересчитать прогноз' }}
        </button>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/AdjustModal.scss"></style>
