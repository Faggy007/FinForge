<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeTab,
  overdraftAmount,
  overdraftTerm,
  showExpressModal,
  toggleFactoring,
  toast
} = useCabinetState()

const mode = ref<'stability' | 'growth'>('stability')

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

function selectVkl() {
  toast('Возобновляемая кредитная линия (ВКЛ) выбрана. Переход к заявке...')
  activeTab.value = 'application'
}

function selectGrowthCredit() {
  toast('Инвестиционный кредит на оборудование выбран. Переход к заявке...')
  activeTab.value = 'application'
}
</script>

<template>
  <div class="space-y-5">
    <div class="alfa-card p-5">
      <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 class="text-xl font-black text-[#0B1F35] tracking-tight font-heading">
            Финансирование для бизнеса
          </h2>
          <p class="text-xs text-[#505759] mt-1 max-w-2xl">
            Подбор финансовых инструментов под задачу: ликвидация кассового разрыва или инвестиции в рост
          </p>
        </div>

        <div class="flex items-center gap-3">
          <div class="flex items-center bg-[#F2F4F7] p-1 rounded-lg border border-[#E4E6EA] text-xs">
            <button
              @click="mode = 'stability'"
              :class="['px-3 py-1.5 rounded-md font-bold transition-all', mode === 'stability' ? 'bg-white text-[#0B1F35] shadow-xs' : 'text-[#505759] hover:text-[#0B1F35]']"
            >
              Для устойчивости (разрыв)
            </button>
            <button
              @click="mode = 'growth'"
              :class="['px-3 py-1.5 rounded-md font-bold transition-all', mode === 'growth' ? 'bg-white text-[#0B1F35] shadow-xs' : 'text-[#505759] hover:text-[#0B1F35]']"
            >
              Для развития бизнеса
            </button>
          </div>

          <button @click="activeTab = 'radar'" class="btn-alfa-secondary text-xs self-start lg:self-center">
            ← К дашборду
          </button>
        </div>
      </div>
    </div>

    <div v-if="mode === 'stability'" class="grid grid-cols-1 md:grid-cols-3 gap-5">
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

    <div v-else class="grid grid-cols-1 md:grid-cols-3 gap-5">
      <div class="alfa-card p-5 border border-[#B2E5D0] flex flex-col justify-between relative bg-white shadow-xs">
        <div class="absolute -top-3 left-4 bg-[#00A86B] text-white text-[10px] font-black px-2.5 py-0.5 rounded uppercase tracking-wider">
          Высокая окупаемость
        </div>
        <div>
          <div class="flex items-center justify-between text-xs mt-1">
            <span class="font-bold text-[#505759] uppercase text-[10px]">Инвестиционный продукт</span>
            <span class="text-xs font-bold text-[#00A86B]">Срок 36 месяцев</span>
          </div>
          <h3 class="text-lg font-black text-[#0B1F35] mt-2 font-heading">Кредит на оборудование</h3>
          <p class="text-xs text-[#505759] mt-1 leading-relaxed">
            Покупка нового оборудования на 3,5 млн ₽ с ростом ежемесячной выручки на +620 000 ₽. Срок окупаемости — 22 месяца.
          </p>
          <div class="space-y-2 mt-4 pt-3 border-t border-[#E4E6EA] text-xs">
            <div class="flex justify-between">
              <span class="text-[#505759]">Сумма кредита:</span>
              <span class="font-num font-bold text-[#0B1F35]">2 800 000 ₽</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Собственный взнос (20%):</span>
              <span class="font-num font-bold text-[#0B1F35]">700 000 ₽</span>
            </div>
            <div class="flex justify-between bg-[#EAF7EE] p-2 rounded-lg">
              <span class="font-bold text-[#00A86B]">Безопасный платеж:</span>
              <span class="font-num font-black text-[#00A86B]">~98 400 ₽ / мес</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Прогноз окупаемости:</span>
              <span class="font-bold text-[#00A86B]">22 месяца</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Стресс-тест (−20% выручки):</span>
              <span class="font-num text-[#0B1F35]">Запас 430 000 ₽</span>
            </div>
          </div>
        </div>
        <div class="mt-5 pt-3 border-t border-[#E4E6EA]">
          <button @click="selectGrowthCredit" class="btn-alfa-primary w-full">
            Подать заявку на развитие
          </button>
          <div class="text-center text-[10px] text-[#505759] mt-1.5 font-num">Предзаполненные данные ООО «Вектор»</div>
        </div>
      </div>

      <div class="alfa-card p-5 flex flex-col justify-between bg-white">
        <div>
          <div class="flex items-center justify-between text-xs">
            <span class="font-bold text-[#505759] uppercase text-[10px]">Оборотный капитал</span>
            <span class="text-xs font-medium text-[#505759]">Срок до 18 месяцев</span>
          </div>
          <h3 class="text-lg font-black text-[#0B1F35] mt-2 font-heading">Оборотный кредит под контракт</h3>
          <p class="text-xs text-[#505759] mt-1 leading-relaxed">
            Закупка комплектующих и фурнитуры для выполнения крупного оптового заказа с погашением после расчета заказчика.
          </p>
          <div class="space-y-2 mt-4 pt-3 border-t border-[#E4E6EA] text-xs">
            <div class="flex justify-between">
              <span class="text-[#505759]">Сумма транша:</span>
              <span class="font-num font-bold text-[#0B1F35]">до 2 000 000 ₽</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Ставка:</span>
              <span class="font-num font-bold text-[#0B1F35]">15.5% годовых</span>
            </div>
            <div class="flex justify-between bg-[#F8F9FA] p-2 rounded-lg">
              <span class="font-bold text-[#0B1F35]">Гибкий график:</span>
              <span class="text-[11px] text-[#505759]">Погашение в конце срока</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Обеспечение:</span>
              <span class="font-bold text-[#00A86B]">Право по контракту</span>
            </div>
          </div>
        </div>
        <div class="mt-5 pt-3 border-t border-[#E4E6EA]">
          <button @click="selectVkl" class="btn-alfa-secondary w-full">
            Рассчитать график траншей
          </button>
          <div class="text-center text-[10px] text-[#505759] mt-1.5 font-num">Без изъятия оборотного капитала</div>
        </div>
      </div>

      <div class="alfa-card p-5 flex flex-col justify-between bg-white">
        <div>
          <div class="flex items-center justify-between text-xs">
            <span class="font-bold text-[#505759] uppercase text-[10px]">Лизинг техники</span>
            <span class="text-xs font-medium text-[#505759]">Срок до 48 месяцев</span>
          </div>
          <h3 class="text-lg font-black text-[#0B1F35] mt-2 font-heading">Альфа-Лизинг станков и авто</h3>
          <p class="text-xs text-[#505759] mt-1 leading-relaxed">
            Обновление парка оборудования без залога с уменьшением налога на прибыль и зачетом НДС со всех платежей.
          </p>
          <div class="space-y-2 mt-4 pt-3 border-t border-[#E4E6EA] text-xs">
            <div class="flex justify-between">
              <span class="text-[#505759]">Аванс:</span>
              <span class="font-num font-bold text-[#0B1F35]">от 15%</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Экономия на налогах:</span>
              <span class="font-bold text-[#00A86B]">до 40% по НДС и прибыли</span>
            </div>
            <div class="flex justify-between bg-[#F8F9FA] p-2 rounded-lg">
              <span class="font-bold text-[#0B1F35]">Влияние на баланс:</span>
              <span class="text-[11px] text-[#505759]">Имущество на балансе лизингодателя</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Влияние на DSR:</span>
              <span class="font-bold text-[#00A86B]">Минимальное</span>
            </div>
          </div>
        </div>
        <div class="mt-5 pt-3 border-t border-[#E4E6EA]">
          <button @click="selectGrowthCredit" class="btn-alfa-secondary w-full">
            Узнать расчет лизинга
          </button>
          <div class="text-center text-[10px] text-[#505759] mt-1.5 font-num">Оформление через онлайн-кабинет</div>
        </div>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/SolutionsView.scss"></style>
