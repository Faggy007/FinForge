<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  showExpressModal,
  overdraftAmount,
  overdraftTerm,
  activateOverdraft
} = useCabinetState()

const smsCode = ref('1234')
const isSigned = ref(false)

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

function formatAmount(val: number) {
  return `${val.toLocaleString('ru-RU')} ₽`
}

function handleConfirm() {
  isSigned.value = true
  activateOverdraft()
  setTimeout(() => {
    isSigned.value = false
    showExpressModal.value = false
  }, 1800)
}

function handleClose() {
  showExpressModal.value = false
  isSigned.value = false
}
</script>

<template>
  <div
    v-if="showExpressModal"
    class="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4 animate-in fade-in duration-150 backdrop-blur-[2px]"
  >
    <div class="alfa-card max-w-lg w-full p-6 shadow-2xl">
      <div class="flex items-center justify-between pb-3 border-b border-[#E7E8EB]">
        <div class="flex items-center gap-2.5">
          <svg viewBox="0 0 24 24" class="w-6 h-6 shrink-0 fill-current text-alfa-red" aria-label="Alfa-Bank">
            <path d="M11.9829 5.01168L7.87617 17.0001H10.1583L11.0026 14.4365H15.0135L15.8578 17.0001H18.1399L14.0332 5.01168H11.9829ZM11.6033 12.6288L13.008 8.3512L14.4128 12.6288H11.6033Z"/>
            <path d="M5.5 19H18.5V22H5.5V19Z"/>
          </svg>
          <h3 class="text-sm font-medium text-[#121213] uppercase tracking-wide font-heading">
            Экспресс-активация финансирования
          </h3>
        </div>
        <button @click="handleClose" class="text-xs text-[#5F5F66] hover:text-[#121213] font-bold p-1">✕</button>
      </div>

      <div class="mt-4 p-3.5 bg-[#FFEBEB] border border-[#F9CCCA] rounded-xl text-xs space-y-1.5 font-num">
        <div class="flex justify-between">
          <span class="text-[#5F5F66]">Продукт:</span>
          <span class="font-semibold text-[#121213]">Овердрафт «Экспресс»</span>
        </div>
        <div class="flex justify-between">
          <span class="text-[#5F5F66]">Сумма лимита:</span>
          <span class="font-semibold text-[#EF3124]">{{ formatAmount(overdraftAmount) }}</span>
        </div>
        <div class="flex justify-between">
          <span class="text-[#5F5F66]">Ставка и ориентир переплаты:</span>
          <span class="font-semibold text-[#121213]">14.5% годовых, переплата {{ costOverdraft }} за {{ overdraftTerm }} дней</span>
        </div>
        <div class="flex justify-between">
          <span class="text-[#5F5F66]">Счет зачисления:</span>
          <span class="font-semibold text-[#121213]">р/с •4821 (ООО «Вектор»)</span>
        </div>
      </div>

      <div class="mt-3 p-3 bg-[#F2F3F5] border border-[#E7E8EB] rounded-xl text-[11px] space-y-1">
        <div class="flex items-center gap-1.5 text-[#17D055] font-semibold">
          <span>✓</span> Реквизиты компании подтверждены через ЕГРЮЛ и ФНС
        </div>
        <div class="flex items-center gap-1.5 text-[#17D055] font-semibold">
          <span>✓</span> Скоринг пройден: 842 / 1000 баллов (Зеленый коридор)
        </div>
      </div>

      <div v-if="!isSigned" class="mt-4 space-y-2 text-xs">
        <label class="font-medium text-[#121213] block">
          Код подтверждения из СМС:
        </label>
        <div class="flex gap-2">
          <input
            type="text"
            maxlength="4"
            v-model="smsCode"
            class="input-alfa w-24 text-center font-num font-semibold text-base tracking-widest text-[#121213]"
          />
          <button @click="handleConfirm" class="btn-alfa-primary flex-1 text-xs">
            Подписать и перевести на р/с
          </button>
        </div>
        <div class="text-[11px] text-[#5F5F66]">СМС отправлено на номер директора: +7 (913) •••-45-89</div>
      </div>

      <div v-else class="mt-4 p-3.5 bg-[#DFF8E5] border border-[#BBE8C3] rounded-xl text-xs">
        <div class="text-[#01A53D] font-semibold">Лимит {{ formatAmount(overdraftAmount) }} успешно активирован!</div>
        <p class="text-[#01A53D] mt-1 text-[11px] leading-relaxed">
          Баланс пополнен, платеж ООО «СеверСталь» защищен от срыва. Дефицит полностью устранен.
        </p>
      </div>

      <div class="mt-6 flex justify-end gap-2 pt-3 border-t border-[#E7E8EB]">
        <button @click="handleClose" class="btn-alfa-secondary text-xs">Закрыть</button>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ExpressSignModal.scss"></style>
