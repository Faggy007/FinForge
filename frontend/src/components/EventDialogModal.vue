<script setup lang="ts">
import { ref } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const { showEventDialog, addPayment } = useCabinetState()

const eventType = ref<'income' | 'expense'>('expense')
const eventName = ref('')
const eventAmount = ref<number | null>(null)
const eventDate = ref('2026-11-10')
const eventFlexibility = ref<'FIXED' | 'MOVABLE'>('FIXED')

function handleSubmit() {
  if (!eventName.value || !eventAmount.value) return
  const req = eventFlexibility.value === 'FIXED' ? 'MANDATORY' : 'PLANNED'
  addPayment(eventName.value, eventAmount.value, eventType.value, eventDate.value, eventFlexibility.value, req)
  eventName.value = ''
  eventAmount.value = null
  showEventDialog.value = false
}
</script>

<template>
  <div
    v-if="showEventDialog"
    class="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4 animate-in fade-in duration-150 backdrop-blur-[2px]"
  >
    <div class="alfa-card max-w-md w-full p-6 shadow-2xl">
      <div class="flex items-center justify-between pb-3 border-b border-[#E7E8EB]">
        <div>
          <h2 class="text-base font-medium text-[#121213] font-heading">Добавить счёт или платёж</h2>
        </div>
        <button
          type="button"
          @click="showEventDialog = false"
          class="text-[#5F5F66] hover:text-[#121213] p-1 rounded-md"
          aria-label="Закрыть"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <form @submit.prevent="handleSubmit" class="space-y-3.5 mt-4 text-xs">
        <div>
          <label class="font-medium text-[#5F5F66] block mb-1">Тип операции:</label>
          <select v-model="eventType" class="input-alfa w-full font-medium">
            <option value="expense">Расход (списание)</option>
            <option value="income">Поступление (приход)</option>
          </select>
        </div>

        <div>
          <label class="font-medium text-[#5F5F66] block mb-1">Название / Контрагент:</label>
          <input
            v-model="eventName"
            required
            placeholder="Например, Оплата поставщику за фурнитуру"
            class="input-alfa w-full"
          />
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="font-medium text-[#5F5F66] block mb-1">Сумма (₽):</label>
            <input
              v-model.number="eventAmount"
              required
              type="number"
              min="1"
              placeholder="250000"
              class="input-alfa w-full font-num font-semibold"
            />
          </div>
          <div>
            <label class="font-medium text-[#5F5F66] block mb-1">Дата платежа:</label>
            <input
              v-model="eventDate"
              required
              type="date"
              class="input-alfa w-full font-num"
            />
          </div>
        </div>

        <div>
          <label class="font-medium text-[#5F5F66] block mb-1">Обязательность:</label>
          <select v-model="eventFlexibility" class="input-alfa w-full">
            <option value="FIXED">Обязательное (нельзя перенести)</option>
            <option value="MOVABLE">Можно перенести при необходимости</option>
          </select>
        </div>

        <div class="mt-6 flex justify-end gap-2.5 pt-4 border-t border-[#E7E8EB]">
          <button type="button" @click="showEventDialog = false" class="btn-alfa-secondary text-xs">
            Отмена
          </button>
          <button type="submit" class="btn-alfa-primary text-xs">
            Добавить и пересчитать прогноз
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/EventDialogModal.scss"></style>
