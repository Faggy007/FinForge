<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  isOverdraftActive,
  overdraftAmount,
  overdraftTerm,
  showExpressModal
} = useCabinetState()

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

function formatAmount(val: number) {
  return `${val.toLocaleString('ru-RU')} ₽`
}
</script>

<template>
  <div class="alfa-card p-5 border border-[#E4E6EA] bg-white relative shadow-xs">
    <div class="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-[#E4E6EA] gap-3">
      <div>
        <div class="text-[11px] font-bold uppercase tracking-wider text-[#EF3124]">
          Рекомендованное решение банка
        </div>
        <h3 class="text-base font-black text-[#0B1F35] mt-0.5 font-heading">
          Овердрафт «Экспресс» на {{ formatAmount(overdraftAmount) }}
        </h3>
        <p class="text-xs text-[#505759] mt-1">
          <template v-if="!isOverdraftActive">
            Ликвидирует прогнозируемый кассовый разрыв. Автоматическое погашение при поступлении средств от контрагентов.
          </template>
          <template v-else>
            Лимит активирован. Средства доступны на счете •4821, платежи защищены.
          </template>
        </p>
      </div>

      <div class="text-left sm:text-right shrink-0">
        <div class="text-[11px] text-[#505759]">Переплата за {{ overdraftTerm }} дней:</div>
        <div class="text-xl font-black font-num text-[#EF3124]">
          {{ costOverdraft }}
        </div>
        <div class="text-[10px] text-[#505759] font-num">Ставка 14.5%, без залога</div>
      </div>
    </div>

    <div class="mt-4 flex flex-col 2xl:flex-row items-stretch 2xl:items-center justify-between gap-3">
      <div class="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 bg-[#F8F9FA] px-3.5 py-2.5 rounded-lg border border-[#E4E6EA] flex-1">
        <div class="flex-1 min-w-0">
          <div class="flex items-center justify-between text-xs">
            <span class="text-[11px] font-medium text-[#505759]">Сумма</span>
            <span class="font-black font-num text-[#0B1F35]">{{ formatAmount(overdraftAmount) }}</span>
          </div>
          <div class="mt-1.5 flex items-center">
            <input
              type="range"
              min="200000"
              max="2500000"
              step="50000"
              v-model.number="overdraftAmount"
              class="alfa-slider w-full"
            />
          </div>
        </div>

        <div class="h-6 w-[1px] bg-[#E4E6EA] hidden sm:block"></div>

        <div class="flex-1 min-w-0">
          <div class="flex items-center justify-between text-xs">
            <span class="text-[11px] font-medium text-[#505759]">Срок</span>
            <span class="font-black font-num text-[#0B1F35]">{{ overdraftTerm }} дней</span>
          </div>
          <div class="mt-1.5 flex items-center">
            <input
              type="range"
              min="7"
              max="60"
              step="1"
              v-model.number="overdraftTerm"
              class="alfa-slider w-full"
            />
          </div>
        </div>
      </div>

      <button
        v-if="!isOverdraftActive"
        @click="showExpressModal = true"
        class="btn-alfa-primary text-xs py-2.5 px-4 shrink-0 whitespace-nowrap justify-center"
      >
        Подписать СМС и активировать (45 сек)
      </button>
      <div
        v-else
        class="px-4 py-2.5 rounded-lg bg-[#EAF7EE] text-[#00A86B] font-bold text-xs flex items-center justify-center gap-1.5 shrink-0"
      >
        <span>✓</span> Лимит активен на счете
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/QuickSolution.scss"></style>
