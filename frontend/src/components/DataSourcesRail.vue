<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'
import type { Horizon } from '../types'

const { currentHorizon, setHorizon, showEventDialog } = useCabinetState()

const futureFilter = ref<'all' | 'income' | 'expense'>('all')

interface FutureItem {
  id: string
  date: string
  title: string
  subtitle: string
  amount: number
  type: 'income' | 'expense'
}

const futureItems = ref<FutureItem[]>([
  {
    id: 'f1',
    date: '25 окт',
    title: 'Зарплата',
    subtitle: 'Регулярный платеж',
    amount: -420000,
    type: 'expense'
  },
  {
    id: 'f2',
    date: '28 окт',
    title: 'ООО «СеверСталь»',
    subtitle: 'Счет № 489-С',
    amount: -1240000,
    type: 'expense'
  },
  {
    id: 'f3',
    date: '28 окт',
    title: 'ЕНП (ФНС)',
    subtitle: 'Налог за 3 кв.',
    amount: -420000,
    type: 'expense'
  },
  {
    id: 'f4',
    date: '08 ноя',
    title: 'ООО «Вектор-Снаб»',
    subtitle: 'Дебиторская задолженность',
    amount: 750000,
    type: 'income'
  },
  {
    id: 'f5',
    date: '12 ноя',
    title: 'ООО «ДомПроект»',
    subtitle: 'Оплата по договору №128',
    amount: 1200000,
    type: 'income'
  }
])

const filteredFutureItems = computed(() => {
  if (futureFilter.value === 'all') return futureItems.value
  return futureItems.value.filter(item => item.type === futureFilter.value)
})
</script>

<template>
  <div class="space-y-4">
    <div class="alfa-card p-4">
      <div class="flex items-center justify-between pb-2 border-b border-[#E4E6EA]">
        <h3 class="text-xs font-black text-[#0B1F35] uppercase tracking-wide font-heading">
          Прогноз баланса
        </h3>
        <span class="text-[10px] text-[#00A86B] font-bold">Точность 82%</span>
      </div>
      <p class="text-xs text-[#505759] mt-2 leading-relaxed">
        Модель Cash Flow учитывает выписки Альфа-Банка, график 1С и периодичность расчетов.
      </p>

      <div class="mt-3">
        <label class="text-[11px] font-bold text-[#505759] block mb-1">Горизонт прогноза:</label>
        <div class="flex items-center bg-[#F2F4F7] p-0.5 rounded text-xs border border-[#E4E6EA] font-num w-full">
          <button
            @click="setHorizon(30)"
            :class="['flex-1 py-1 px-1 rounded text-[11px] text-center whitespace-nowrap transition-colors', currentHorizon === 30 ? 'font-bold bg-white text-[#0B1F35] shadow-xs' : 'font-medium text-[#505759] hover:text-[#0B1F35]']"
          >
            30 дней
          </button>
          <button
            @click="setHorizon(60)"
            :class="['flex-1 py-1 px-1 rounded text-[11px] text-center whitespace-nowrap transition-colors', currentHorizon === 60 ? 'font-bold bg-white text-[#0B1F35] shadow-xs' : 'font-medium text-[#505759] hover:text-[#0B1F35]']"
          >
            60 дней
          </button>
          <button
            @click="setHorizon(90)"
            :class="['flex-1 py-1 px-1 rounded text-[11px] text-center whitespace-nowrap transition-colors', currentHorizon === 90 ? 'font-bold bg-white text-[#0B1F35] shadow-xs' : 'font-medium text-[#505759] hover:text-[#0B1F35]']"
          >
            90 дней
          </button>
        </div>
      </div>

      <div class="mt-3 pt-2.5 border-t border-[#E4E6EA] flex justify-between text-[11px] text-[#505759]">
        <span>Неснижаемый буфер:</span>
        <strong class="text-[#0B1F35] font-num">300 000 ₽</strong>
      </div>
    </div>

    <div class="alfa-card p-4">
      <div class="flex items-center justify-between pb-2 border-b border-[#E4E6EA]">
        <div class="flex items-center gap-1.5">
          <span class="w-2 h-2 rounded-full bg-[#00A86B]"></span>
          <h3 class="text-xs font-black text-[#0B1F35] uppercase tracking-wide font-heading">
            История (API Альфа-Банка)
          </h3>
        </div>
        <span class="text-[10px] text-[#505759] font-num">10:30</span>
      </div>

      <div class="mt-2.5 space-y-2 text-xs">
        <div class="p-2 bg-[#F8F9FA] rounded border border-[#E4E6EA] flex items-center justify-between">
          <div>
            <div class="font-bold text-[#0B1F35]">Выписки по счетам</div>
            <div class="text-[10px] text-[#505759]">Синхронизировано онлайн</div>
          </div>
          <span class="text-[11px] font-bold text-[#00A86B]">✓ 3 счета</span>
        </div>
        <div class="p-2 bg-[#F8F9FA] rounded border border-[#E4E6EA] flex items-center justify-between">
          <div>
            <div class="font-bold text-[#0B1F35]">Интеграция с 1С:Предприятие</div>
            <div class="text-[10px] text-[#505759]">Регулярные начисления</div>
          </div>
          <span class="text-[11px] font-bold text-[#00A86B]">✓ Актуально</span>
        </div>
      </div>
    </div>

    <div class="alfa-card p-4 bg-gradient-to-b from-[#FFFFFF] to-[#F8F9FA] border border-[#CBD5E0]">
      <div class="flex items-center justify-between">
        <div>
          <h3 class="text-xs font-black text-[#0B1F35] uppercase tracking-wide font-heading">
            + Счета (руками)
          </h3>
          <p class="text-[11px] text-[#505759] mt-0.5">
            Внесите планируемый счет или накладную
          </p>
        </div>
      </div>
      <button @click="showEventDialog = true" class="w-full mt-3 btn-alfa-primary text-xs py-2">
        + Внести счет или платеж
      </button>
    </div>

    <div class="alfa-card p-4">
      <div class="flex items-center justify-between pb-2 border-b border-[#E4E6EA]">
        <h3 class="text-xs font-black text-[#0B1F35] uppercase tracking-wide font-heading">
          Будущие +- траты
        </h3>
        <div class="flex gap-1 text-[10px]">
          <button
            @click="futureFilter = 'all'"
            :class="['px-1.5 py-0.5 rounded transition-colors', futureFilter === 'all' ? 'font-bold bg-[#0B1F35] text-white' : 'text-[#505759] hover:bg-[#E4E6EA]']"
          >
            Все
          </button>
          <button
            @click="futureFilter = 'income'"
            :class="['px-1.5 py-0.5 rounded transition-colors', futureFilter === 'income' ? 'font-bold bg-[#0B1F35] text-white' : 'text-[#505759] hover:bg-[#E4E6EA]']"
          >
            +
          </button>
          <button
            @click="futureFilter = 'expense'"
            :class="['px-1.5 py-0.5 rounded transition-colors', futureFilter === 'expense' ? 'font-bold bg-[#0B1F35] text-white' : 'text-[#505759] hover:bg-[#E4E6EA]']"
          >
            −
          </button>
        </div>
      </div>

      <div class="mt-2.5 divide-y divide-[#E4E6EA] text-xs">
        <div
          v-for="item in filteredFutureItems"
          :key="item.id"
          class="py-2 flex items-center justify-between"
        >
          <div>
            <div class="font-bold text-[#0B1F35]">{{ item.date }} · {{ item.title }}</div>
            <div class="text-[10px] text-[#505759]">{{ item.subtitle }}</div>
          </div>
          <span :class="['font-num font-bold', item.type === 'income' ? 'text-[#00A86B]' : 'text-[#EF3124]']">
            {{ item.amount > 0 ? '+' : '' }}{{ item.amount.toLocaleString('ru-RU') }} ₽
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/DataSourcesRail.scss"></style>
