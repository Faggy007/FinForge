<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeTab,
  overdraftAmount,
  overdraftTerm,
  companyData,
  balancesData,
  startExpressApplication,
  submitCurrentApplication,
  activeApplication,
  toast
} = useCabinetState()

const agreeBki = ref(true)
const sending = ref(false)
const uidFallback = 'ALFA-EXP-2026-9042'

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

const monthlyInflow = computed(() => {
  const delta = Number(balancesData.value.monthDelta || 4820000)
  return Math.abs(delta >= 1000000 ? delta : 4820000)
})

function formatAmount(val: number) {
  return `${val.toLocaleString('ru-RU')} ₽`
}

async function dispatchToConveyor() {
  if (!agreeBki.value) {
    toast('Нужно согласие на запрос в БКИ')
    return
  }
  sending.value = true
  try {
    await startExpressApplication()
    await submitCurrentApplication()
    toast('Заявка отправлена в кредитный конвейер. Запущен скоринг...')
    activeTab.value = 'conveyor'
  } catch (err: any) {
    console.warn(err)
    toast(err?.message || 'Не удалось отправить заявку')
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div class="application-view">
    <div class="application-view__card">
      <div class="application-view__header">
        <div>
          <h2 class="application-view__header-title font-heading">
            Онлайн-заявка на финансирование
          </h2>
          <p class="application-view__header-subtitle">
            Данные организации предзаполнены из профиля Альфа-Бизнес
          </p>
        </div>
        <div class="application-view__header-uid">
          УИД: {{ activeApplication?.id || uidFallback }}
        </div>
      </div>

      <div class="application-view__alert">
        <div>
          <div class="text-[10px] font-semibold uppercase tracking-wider text-[#EF3124]">Выбранный продукт</div>
          <div class="text-sm font-medium text-[#121213]">Овердрафт «Экспресс» на {{ formatAmount(overdraftAmount) }}</div>
        </div>
        <div class="text-left sm:text-right font-num">
          <div class="text-[11px] text-[#5F5F66]">Условия:</div>
          <div class="font-semibold text-[#121213]">14.5% годовых ({{ costOverdraft }} за {{ overdraftTerm }} дней)</div>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mt-5 text-xs">
        <div>
          <label class="text-[10px] font-semibold uppercase text-[#5F5F66] block mb-1">Наименование (ЕГРЮЛ)</label>
          <div class="input-alfa bg-[#EDEEF0] font-semibold flex justify-between items-center">
            <span>{{ companyData.name || 'ООО «Вектор»' }}</span>
            <span class="text-[10px] text-[#17D055] font-semibold">✓ ФНС</span>
          </div>
        </div>
        <div>
          <label class="text-[10px] font-semibold uppercase text-[#5F5F66] block mb-1">ИНН / КПП</label>
          <div class="input-alfa bg-[#EDEEF0] font-num flex justify-between items-center">
            <span>{{ companyData.inn || '5401234567' }} / {{ companyData.kpp || '540101001' }}</span>
            <span class="text-[10px] text-[#17D055] font-semibold">✓ Проверен</span>
          </div>
        </div>
        <div>
          <label class="text-[10px] font-semibold uppercase text-[#5F5F66] block mb-1">ОГРН</label>
          <div class="input-alfa bg-[#EDEEF0] font-num flex justify-between items-center">
            <span>{{ companyData.ogrn || '1155476012345' }}</span>
            <span class="text-[10px] text-[#17D055] font-semibold">✓ Действует</span>
          </div>
        </div>
        <div>
          <label class="text-[10px] font-semibold uppercase text-[#5F5F66] block mb-1">Генеральный директор</label>
          <div class="input-alfa bg-[#EDEEF0] font-semibold flex justify-between items-center">
            <span>{{ companyData.ceo || 'Соколов Алексей Сергеевич' }}</span>
            <span class="text-[10px] text-[#17D055] font-semibold">✓ Паспорт</span>
          </div>
        </div>
        <div>
          <label class="text-[10px] font-semibold uppercase text-[#5F5F66] block mb-1">Расчетный счет зачисления</label>
          <div class="input-alfa bg-[#EDEEF0] font-num flex justify-between items-center">
            <span>{{ companyData.accountNumber || '40702810900000004821' }}</span>
            <span class="text-[10px] text-[#17D055] font-semibold">✓ Альфа-Банк</span>
          </div>
        </div>
        <div>
          <label class="text-[10px] font-semibold uppercase text-[#5F5F66] block mb-1">Среднемесячные поступления</label>
          <div class="input-alfa bg-[#EDEEF0] font-num font-semibold text-[#121213] flex justify-between items-center">
            <span>{{ formatAmount(monthlyInflow) }} / мес</span>
            <span class="text-[10px] text-[#17D055] font-semibold">✓ Выписка</span>
          </div>
        </div>
      </div>

      <div class="mt-5 p-3.5 bg-[#F2F3F5] border border-[#E7E8EB] rounded-xl space-y-2 text-xs">
        <label class="flex items-start gap-2.5 cursor-pointer">
          <input v-model="agreeBki" type="checkbox" class="mt-0.5 rounded text-[#EF3124]" />
          <span class="text-[#121213]">
            Подтверждаю актуальность сведений об организации и выражаю согласие на получение отчета из Бюро кредитных историй (БКИ).
          </span>
        </label>
        <div class="text-[11px] text-[#5F5F66] pl-6">
          Банковские данные компании защищены и переданы через доверенную сессию Альфа-Бизнес.
        </div>
      </div>

      <div class="application-view__actions">
        <div class="text-xs text-[#5F5F66] font-num">
          Автоматическое решение конвейера: <strong>&lt; 45 секунд</strong>
        </div>
        <button @click="dispatchToConveyor" class="btn-alfa-primary w-full sm:w-auto" :disabled="sending || !agreeBki">
          {{ sending ? 'Отправка...' : 'Отправить заявку на скоринг' }}
        </button>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ApplicationView.scss"></style>
