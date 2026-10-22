<script setup lang="ts">
import { ref } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const { showAdjustModal, toast } = useCabinetState()

const counterparty = ref('ООО «Вектор-Снаб» (Дебиторская задолженность)')
const amount = ref('750 000 ₽')
const date = ref('2026-11-08')
const documentBase = ref('Договор поставки № 104 с графиком')
const obligationType = ref('plan')

function saveAndRecalc() {
  toast('Дата платежа скорректирована. Прогноз ликвидности пересчитан.')
  showAdjustModal.value = false
}
</script>

<template>
  <div
    v-if="showAdjustModal"
    class="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4 animate-in fade-in duration-150 backdrop-blur-[2px]"
  >
    <div class="alfa-card max-w-md w-full p-6 shadow-xl">
      <div class="flex items-center justify-between pb-3 border-b border-[#E7E8EB]">
        <h3 class="text-sm font-medium text-[#121213] uppercase tracking-wide font-heading">
          Скорректировать событие платежа
        </h3>
        <button @click="showAdjustModal = false" class="text-xs text-[#5F5F66] hover:text-[#121213] font-bold p-1">✕</button>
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
          <label class="font-medium text-[#5F5F66] block mb-1">Основание документа (финансовый слой):</label>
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
            <option value="plan">Плановое (переносимое при необходимости)</option>
            <option value="mandatory">Обязательное (фиксированный срок)</option>
          </select>
        </div>
      </div>

      <div class="mt-6 flex justify-end gap-2.5 pt-4 border-t border-[#E7E8EB]">
        <button @click="showAdjustModal = false" class="btn-alfa-secondary text-xs">Отмена</button>
        <button @click="saveAndRecalc" class="btn-alfa-primary text-xs">Пересчитать прогноз</button>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/AdjustModal.scss"></style>
