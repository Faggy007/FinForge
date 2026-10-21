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
    class="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4 animate-in fade-in duration-150"
  >
    <div class="alfa-card max-w-lg w-full p-6 shadow-2xl">
      <div class="flex items-center justify-between pb-3 border-b border-[#E4E6EA]">
        <div class="flex items-center gap-2">
          <span class="w-6 h-6 rounded bg-[#EF3124] text-white flex items-center justify-center font-bold text-xs">А</span>
          <h3 class="text-sm font-black text-[#0B1F35] uppercase tracking-wide font-heading">
            Экспресс-активация финансирования
          </h3>
        </div>
        <button @click="handleClose" class="text-xs text-[#505759] hover:text-[#0B1F35] font-bold p-1">✕</button>
      </div>

      <div class="mt-4 p-3.5 bg-[#FFF5F5] border border-[#FED7D7] rounded-lg text-xs space-y-1.5 font-num">
        <div class="flex justify-between">
          <span class="text-[#505759]">Продукт:</span>
          <span class="font-bold text-[#0B1F35]">Овердрафт «Экспресс»</span>
        </div>
        <div class="flex justify-between">
          <span class="text-[#505759]">Сумма лимита:</span>
          <span class="font-bold text-[#EF3124]">{{ formatAmount(overdraftAmount) }}</span>
        </div>
        <div class="flex justify-between">
          <span class="text-[#505759]">Ставка и ориентир переплаты:</span>
          <span class="font-bold text-[#0B1F35]">14.5% годовых, переплата {{ costOverdraft }} за {{ overdraftTerm }} дней</span>
        </div>
        <div class="flex justify-between">
          <span class="text-[#505759]">Счет зачисления:</span>
          <span class="font-bold text-[#0B1F35]">р/с •4821 (ООО «Вектор»)</span>
        </div>
      </div>

      <div class="mt-3 p-3 bg-[#F8F9FA] border border-[#E4E6EA] rounded-lg text-[11px] space-y-1">
        <div class="flex items-center gap-1.5 text-[#00A86B] font-bold">
          <span>✓</span> Реквизиты компании подтверждены через ЕГРЮЛ и ФНС
        </div>
        <div class="flex items-center gap-1.5 text-[#00A86B] font-bold">
          <span>✓</span> Скоринг пройден: 842 / 1000 баллов (Зеленый коридор)
        </div>
      </div>

      <div v-if="!isSigned" class="mt-4 space-y-2 text-xs">
        <label class="font-bold text-[#0B1F35] block">
          Код подтверждения из СМС:
        </label>
        <div class="flex gap-2">
          <input
            type="text"
            maxlength="4"
            v-model="smsCode"
            class="input-alfa w-24 text-center font-num font-bold text-base tracking-widest text-[#0B1F35]"
          />
          <button @click="handleConfirm" class="btn-alfa-primary flex-1 text-xs">
            Подписать и перевести на р/с
          </button>
        </div>
        <div class="text-[11px] text-[#505759]">СМС отправлено на номер директора: +7 (913) •••-45-89</div>
      </div>

      <div v-else class="mt-4 p-3 bg-[#EAF7EE] border border-[#B2E5D0] rounded-lg text-xs">
        <div class="text-[#00A86B] font-bold">Лимит {{ formatAmount(overdraftAmount) }} успешно активирован!</div>
        <p class="text-[#00A86B] mt-1 text-[11px]">
          Баланс пополнен, платеж ООО «СеверСталь» защищен от срыва. Дефицит полностью устранен.
        </p>
      </div>

      <div class="mt-5 flex justify-end gap-2 pt-3 border-t border-[#E4E6EA]">
        <button @click="handleClose" class="btn-alfa-secondary text-xs">Закрыть</button>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ExpressSignModal.scss"></style>
