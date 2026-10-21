<script setup lang="ts">
import { computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeTab,
  overdraftAmount,
  overdraftTerm,
  showExpressModal,
  toggleFactoring,
  toast
} = useCabinetState()

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

function selectVkl() {
  toast('Возобновляемая кредитная линия (ВКЛ) выбрана. Переход к заявке...')
  activeTab.value = 'application'
}
</script>

<template>
  <div class="space-y-5">
    <div class="alfa-card p-5">
      <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 class="text-xl font-black text-[#0B1F35] tracking-tight font-heading">
            Кредитные продукты для бизнеса
          </h2>
          <p class="text-xs text-[#505759] mt-1 max-w-2xl">
            Сравнение условий овердрафта, кредитной линии и факторинга
          </p>
        </div>
        <button @click="activeTab = 'radar'" class="btn-alfa-secondary text-xs self-start lg:self-center">
          ← Вернуться к финансовому радару
        </button>
      </div>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
      <div class="alfa-card p-5 border border-[#E4E6EA] flex flex-col justify-between relative bg-white shadow-xs">
        <div class="absolute -top-3 left-4 bg-[#EF3124] text-white text-[10px] font-black px-2.5 py-0.5 rounded uppercase tracking-wider">
          Рекомендация Альфа-Банка
        </div>
        <div>
          <div class="flex items-center justify-between text-xs mt-1">
            <span class="font-bold text-[#505759] uppercase text-[10px]">Кредитный инструмент</span>
            <span class="text-xs font-bold text-[#00A86B]">Одобрение за 45 сек</span>
          </div>
          <h3 class="text-lg font-black text-[#0B1F35] mt-2 font-heading">Овердрафт «Экспресс»</h3>
          <p class="text-xs text-[#505759] mt-1 leading-relaxed">
            Автопокрытие дефицита при оплате счетов поставщиков с автосписанием при первых поступлениях выручки на р/с.
          </p>
          <div class="space-y-2 mt-4 pt-3 border-t border-[#E4E6EA] text-xs">
            <div class="flex justify-between">
              <span class="text-[#505759]">Ставка годовых:</span>
              <span class="font-num font-bold text-[#0B1F35]">14.5%</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Срок пользования:</span>
              <span class="font-num font-bold text-[#0B1F35]">14 дней</span>
            </div>
            <div class="flex justify-between bg-[#FEECEC] p-2 rounded-lg">
              <span class="font-bold text-[#EF3124]">Переплата за период:</span>
              <span class="font-num font-black text-[#EF3124]">{{ costOverdraft }}</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Обеспечение:</span>
              <span class="font-bold text-[#00A86B]">Не требуется</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Влияние на DSR:</span>
              <span class="font-num text-[#0B1F35]">+1.2% (безопасно)</span>
            </div>
          </div>
        </div>
        <div class="mt-5 pt-3 border-t border-[#E4E6EA]">
          <button @click="showExpressModal = true" class="btn-alfa-primary w-full">
            Оформить овердрафт онлайн
          </button>
          <div class="text-center text-[10px] text-[#505759] mt-1.5 font-num">Реквизиты заполняются автоматически</div>
        </div>
      </div>

      <div class="alfa-card p-5 flex flex-col justify-between bg-white">
        <div>
          <div class="flex items-center justify-between text-xs">
            <span class="font-bold text-[#505759] uppercase text-[10px]">Кредитная линия</span>
            <span class="text-xs font-medium text-[#505759]">Срок до 12 месяцев</span>
          </div>
          <h3 class="text-lg font-black text-[#0B1F35] mt-2 font-heading">Возобновляемая линия (ВКЛ)</h3>
          <p class="text-xs text-[#505759] mt-1 leading-relaxed">
            Непрерывный транш для регулярных сезонных закупок с начислением процентов только на фактический остаток долга.
          </p>
          <div class="space-y-2 mt-4 pt-3 border-t border-[#E4E6EA] text-xs">
            <div class="flex justify-between">
              <span class="text-[#505759]">Ставка годовых:</span>
              <span class="font-num font-bold text-[#0B1F35]">16.8%</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Лимит траншей:</span>
              <span class="font-num font-bold text-[#0B1F35]">до 2 000 000 ₽</span>
            </div>
            <div class="flex justify-between bg-[#F8F9FA] p-2 rounded-lg">
              <span class="font-bold text-[#0B1F35]">Переплата за период:</span>
              <span class="font-num font-bold text-[#0B1F35]">~4 770 ₽</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Плата за невыборку:</span>
              <span class="font-num text-[#505759]">0.5% годовых</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Влияние на DSR:</span>
              <span class="font-num text-[#0B1F35]">+3.8%</span>
            </div>
          </div>
        </div>
        <div class="mt-5 pt-3 border-t border-[#E4E6EA]">
          <button @click="selectVkl" class="btn-alfa-secondary w-full">
            Выбрать кредитную линию
          </button>
          <div class="text-center text-[10px] text-[#505759] mt-1.5 font-num">Решение за 15 минут онлайн</div>
        </div>
      </div>

      <div class="alfa-card p-5 flex flex-col justify-between bg-white border border-[#B2E5D0]">
        <div>
          <div class="flex items-center justify-between text-xs">
            <span class="font-bold text-[#00A86B] uppercase text-[10px]">Альтернатива без кредита</span>
            <span class="text-xs font-bold text-[#00A86B]">Без долга на балансе</span>
          </div>
          <h3 class="text-lg font-black text-[#0B1F35] mt-2 font-heading">А-Факторинг без регресса</h3>
          <p class="text-xs text-[#505759] mt-1 leading-relaxed">
            Банк финансирует накладную дебитора ООО «Вектор-Снаб» (750 000 ₽). Деньги на расчетном счете сегодня, риски неплатежа переходят банку.
          </p>
          <div class="space-y-2 mt-4 pt-3 border-t border-[#E4E6EA] text-xs">
            <div class="flex justify-between">
              <span class="text-[#505759]">Комиссия факторинга:</span>
              <span class="font-num font-bold text-[#00A86B]">1.2% единовременно</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Сумма выкупа накладной:</span>
              <span class="font-num font-bold text-[#0B1F35]">750 000 ₽ (90%)</span>
            </div>
            <div class="flex justify-between bg-[#EAF7EE] p-2 rounded-lg">
              <span class="font-bold text-[#00A86B]">Комиссия за сделку:</span>
              <span class="font-num font-black text-[#00A86B]">7 800 ₽</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Кредитная история / БКИ:</span>
              <span class="font-bold text-[#00A86B]">Не затрагивается</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Влияние на DSR:</span>
              <span class="font-num font-bold text-[#00A86B]">0% (долга нет)</span>
            </div>
          </div>
        </div>
        <div class="mt-5 pt-3 border-t border-[#E4E6EA]">
          <button @click="toggleFactoring" class="w-full py-2.5 px-4 rounded-lg bg-[#00A86B] hover:bg-[#00925d] text-white text-xs font-bold transition-colors">
            Передать накладную факторингу
          </button>
          <div class="text-center text-[10px] text-[#00A86B] mt-1.5 font-num">Деньги на р/с через 2 часа</div>
        </div>
      </div>
    </div>
  </div>
</template>
