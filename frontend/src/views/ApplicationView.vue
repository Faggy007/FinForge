<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'
import { api } from '../api'

const { activeTab, overdraftAmount, overdraftTerm, toast } = useCabinetState()

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

function formatAmount(val: number) {
  return `${val.toLocaleString('ru-RU')} ₽`
}

async function dispatchToConveyor() {
  toast('Заявка отправлена в кредитный конвейер. Запущен скоринг...')
  try {
    await api.createApplication({
      productName: 'Овердрафт «Экспресс»',
      productType: 'OVERDRAFT',
      amount: overdraftAmount.value,
      termDays: overdraftTerm.value,
      rate: '14.5%'
    })
  } catch (e) {
    console.warn('API error, using local fallback:', e)
  }
  activeTab.value = 'conveyor'
}
</script>

<template>
  <div class="space-y-5">
    <div class="alfa-card p-5">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-[#E4E6EA] gap-2">
        <div>
          <h2 class="text-xl font-black text-[#0B1F35] font-heading">
            Онлайн-заявка на финансирование
          </h2>
          <p class="text-xs text-[#505759] mt-0.5">Данные организации предзаполнены из профиля Альфа-Бизнес</p>
        </div>
        <div class="text-xs font-num text-[#505759] bg-[#F2F4F7] px-2.5 py-1 rounded-lg border border-[#E4E6EA]">
          УИД: ALFA-EXP-2026-9042
        </div>
      </div>

      <div class="mt-4 p-3.5 bg-[#FFF5F5] border border-[#FED7D7] rounded-lg flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs">
        <div>
          <div class="text-[10px] font-bold uppercase text-[#EF3124]">Выбранный продукт</div>
          <div class="text-sm font-black text-[#0B1F35]">Овердрафт «Экспресс» на {{ formatAmount(overdraftAmount) }}</div>
        </div>
        <div class="text-left sm:text-right font-num">
          <div class="text-[11px] text-[#505759]">Условия:</div>
          <div class="font-bold text-[#0B1F35]">14.5% годовых ({{ costOverdraft }} за {{ overdraftTerm }} дней)</div>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mt-5 text-xs">
        <div>
          <label class="text-[10px] font-bold uppercase text-[#505759] block mb-1">Наименование (ЕГРЮЛ)</label>
          <div class="input-alfa bg-[#F8F9FA] font-bold flex justify-between items-center">
            <span>ООО «Вектор»</span>
            <span class="text-[10px] text-[#00A86B] font-bold">✓ ФНС</span>
          </div>
        </div>
        <div>
          <label class="text-[10px] font-bold uppercase text-[#505759] block mb-1">ИНН / КПП</label>
          <div class="input-alfa bg-[#F8F9FA] font-num flex justify-between items-center">
            <span>5401234567 / 540101001</span>
            <span class="text-[10px] text-[#00A86B] font-bold">✓ Проверен</span>
          </div>
        </div>
        <div>
          <label class="text-[10px] font-bold uppercase text-[#505759] block mb-1">ОГРН</label>
          <div class="input-alfa bg-[#F8F9FA] font-num flex justify-between items-center">
            <span>1155476012345</span>
            <span class="text-[10px] text-[#00A86B] font-bold">✓ Действует</span>
          </div>
        </div>
        <div>
          <label class="text-[10px] font-bold uppercase text-[#505759] block mb-1">Генеральный директор</label>
          <div class="input-alfa bg-[#F8F9FA] font-bold flex justify-between items-center">
            <span>Соколов Алексей Сергеевич</span>
            <span class="text-[10px] text-[#00A86B] font-bold">✓ Паспорт</span>
          </div>
        </div>
        <div>
          <label class="text-[10px] font-bold uppercase text-[#505759] block mb-1">Расчетный счет зачисления</label>
          <div class="input-alfa bg-[#F8F9FA] font-num flex justify-between items-center">
            <span>40702810900000004821</span>
            <span class="text-[10px] text-[#00A86B] font-bold">✓ Альфа-Банк</span>
          </div>
        </div>
        <div>
          <label class="text-[10px] font-bold uppercase text-[#505759] block mb-1">Среднемесячные поступления</label>
          <div class="input-alfa bg-[#F8F9FA] font-num font-bold text-[#0B1F35] flex justify-between items-center">
            <span>4 820 000 ₽ / мес</span>
            <span class="text-[10px] text-[#00A86B] font-bold">✓ Выписка</span>
          </div>
        </div>
      </div>

      <div class="mt-5 p-3.5 bg-[#F8F9FA] border border-[#E4E6EA] rounded-lg space-y-2 text-xs">
        <label class="flex items-start gap-2 cursor-pointer">
          <input type="checkbox" checked class="mt-0.5 rounded text-[#EF3124]" />
          <span class="text-[#0B1F35]">
            Подтверждаю актуальность сведений об организации и выражаю согласие на получение отчета из Бюро кредитных историй (БКИ).
          </span>
        </label>
        <div class="text-[11px] text-[#505759] pl-5">
          Банковские данные компании защищены и переданы через доверенную сессию Альфа-Бизнес.
        </div>
      </div>

      <div class="mt-5 pt-3 border-t border-[#E4E6EA] flex flex-col sm:flex-row items-center justify-between gap-3">
        <div class="text-xs text-[#505759] font-num">
          Автоматическое решение конвейера: <strong>&lt; 45 секунд</strong>
        </div>
        <button @click="dispatchToConveyor" class="btn-alfa-primary w-full sm:w-auto">
          Отправить заявку на скоринг
        </button>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ApplicationView.scss"></style>
