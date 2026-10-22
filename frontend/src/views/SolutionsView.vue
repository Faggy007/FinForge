<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeTab,
  activeScenario,
  overdraftAmount,
  overdraftTerm,
  showExpressModal,
  toggleFactoring,
  startGrowthApplication,
  submitCurrentApplication,
  toast
} = useCabinetState()

const mode = ref<'stability' | 'growth'>(activeScenario.value === 'growth' ? 'growth' : 'stability')
const growthSubmitting = ref(false)

watch(activeScenario, (scen) => {
  mode.value = scen === 'growth' ? 'growth' : 'stability'
})

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

function setMode(next: 'stability' | 'growth') {
  mode.value = next
  activeScenario.value = next === 'growth' ? 'growth' : 'gap'
}

function selectVkl() {
  toast('Возобновляемая кредитная линия (ВКЛ) выбрана. Переход к заявке...')
  activeTab.value = 'application'
}

async function selectGrowthCredit() {
  if (growthSubmitting.value) return
  growthSubmitting.value = true
  try {
    await startGrowthApplication()
    await submitCurrentApplication()
    toast('Инвесткредит: заявка ушла в конвейер. Смотрите решение банка.')
    activeTab.value = 'conveyor'
  } catch (err: any) {
    console.warn(err)
    toast(err?.message || 'Не удалось создать заявку на развитие')
    activeTab.value = 'application'
  } finally {
    growthSubmitting.value = false
  }
}
</script>

<template>
  <div class="solutions-view">
    <div class="solutions-view__header">
      <div class="solutions-view__header-row">
        <div>
          <h2 class="solutions-view__header-title font-heading">
            Финансирование для бизнеса
          </h2>
          <p class="solutions-view__header-subtitle">
            Подбор финансовых инструментов под задачу: ликвидация кассового разрыва или инвестиции в рост
          </p>
        </div>

        <div class="solutions-view__header-actions">
          <div class="solutions-view__header-toggle">
            <button
              @click="setMode('stability')"
              :class="[mode === 'stability' && 'active']"
            >
              Для устойчивости (разрыв)
            </button>
            <button
              @click="setMode('growth')"
              :class="[mode === 'growth' && 'active']"
            >
              Для развития бизнеса
            </button>
          </div>

          <button @click="activeTab = 'radar'" class="btn-alfa-secondary text-xs">
            ← К дашборду
          </button>
        </div>
      </div>
    </div>

    <div v-if="mode === 'stability'" class="solutions-view__grid">
      <div class="solutions-view__product-card solutions-view__product-card--recommended">
        <div class="solutions-view__product-card-badge">
          Рекомендация Альфа-Банка
        </div>
        <div>
          <div class="solutions-view__product-card-meta">
            <span class="type">Кредитный инструмент</span>
            <span class="speed">Одобрение за 45 сек</span>
          </div>
          <h3 class="solutions-view__product-card-title font-heading">Овердрафт «Экспресс»</h3>
          <p class="solutions-view__product-card-desc">
            Автопокрытие дефицита при оплате счетов поставщиков с автосписанием при первых поступлениях выручки на р/с.
          </p>
          <div class="solutions-view__product-card-params">
            <div class="param-row">
              <span class="param-label">Ставка годовых:</span>
              <span class="param-value">14.5%</span>
            </div>
            <div class="param-row">
              <span class="param-label">Срок пользования:</span>
              <span class="param-value">14 дней</span>
            </div>
            <div class="param-row param-row--highlight">
              <span class="param-label">Переплата за период:</span>
              <span class="param-value">{{ costOverdraft }}</span>
            </div>
            <div class="param-row">
              <span class="param-label">Обеспечение:</span>
              <span class="text-alfa-green-500 font-semibold">Не требуется</span>
            </div>
            <div class="param-row">
              <span class="param-label">Влияние на DSR:</span>
              <span class="param-value">+1.2% (безопасно)</span>
            </div>
          </div>
        </div>
        <div class="solutions-view__product-card-footer">
          <button @click="showExpressModal = true" class="btn-alfa-primary w-full">
            Подать запрос на овердрафт
          </button>
          <div class="text-center text-[10px] text-alfa-neutral-500 mt-1.5 font-num">Реквизиты заполняются автоматически</div>
        </div>
      </div>

      <div class="solutions-view__product-card">
        <div>
          <div class="solutions-view__product-card-meta">
            <span class="type">Кредитная линия</span>
            <span class="text-xs text-alfa-neutral-500">Срок до 12 месяцев</span>
          </div>
          <h3 class="solutions-view__product-card-title font-heading">Возобновляемая линия (ВКЛ)</h3>
          <p class="solutions-view__product-card-desc">
            Непрерывный транш для регулярных сезонных закупок с начислением процентов только на фактический остаток долга.
          </p>
          <div class="solutions-view__product-card-params">
            <div class="param-row">
              <span class="param-label">Ставка годовых:</span>
              <span class="param-value">16.8%</span>
            </div>
            <div class="param-row">
              <span class="param-label">Лимит траншей:</span>
              <span class="param-value">до 2 000 000 ₽</span>
            </div>
            <div class="param-row">
              <span class="param-label">Срок транша:</span>
              <span class="param-value">до 90 дней</span>
            </div>
            <div class="param-row">
              <span class="param-label">Обеспечение:</span>
              <span class="text-alfa-neutral-600 font-medium">Поручительство</span>
            </div>
            <div class="param-row">
              <span class="param-label">Влияние на DSR:</span>
              <span class="param-value">+2.8%</span>
            </div>
          </div>
        </div>
        <div class="solutions-view__product-card-footer">
          <button @click="selectVkl" class="btn-alfa-secondary w-full">
            Выбрать кредитную линию
          </button>
          <div class="text-center text-[10px] text-alfa-neutral-500 mt-1.5 font-num">Рассмотрение до 1 рабочего дня</div>
        </div>
      </div>

      <div class="solutions-view__product-card">
        <div>
          <div class="solutions-view__product-card-meta">
            <span class="type">Без кредитной нагрузки</span>
            <span class="speed">Без долга на балансе</span>
          </div>
          <h3 class="solutions-view__product-card-title font-heading">Альфа-Факторинг</h3>
          <p class="solutions-view__product-card-desc">
            Деньги в день отгрузки против уступки дебиторской задолженности ООО «Вектор-Снаб» (накладная на 750 000 ₽).
          </p>
          <div class="solutions-view__product-card-params">
            <div class="param-row">
              <span class="param-label">Комиссия факторинга:</span>
              <span class="param-value">от 1.8%</span>
            </div>
            <div class="param-row">
              <span class="param-label">Аванс поставщику:</span>
              <span class="param-value">до 95% суммы</span>
            </div>
            <div class="param-row">
              <span class="param-label">Срок финансирования:</span>
              <span class="param-value">до 120 дней отсрочки</span>
            </div>
            <div class="param-row">
              <span class="param-label">Нагрузка на баланс:</span>
              <span class="text-alfa-green-500 font-semibold">0% (не кредит)</span>
            </div>
            <div class="param-row">
              <span class="param-label">Влияние на DSR:</span>
              <span class="text-alfa-green-500 font-semibold">Не изменяет</span>
            </div>
          </div>
        </div>
        <div class="solutions-view__product-card-footer">
          <button @click="toggleFactoring" class="btn-alfa-secondary w-full">
            Уступить накладную в факторинг
          </button>
          <div class="text-center text-[10px] text-alfa-neutral-500 mt-1.5 font-num">Интеграция с ЭДО Диадок / СБИС</div>
        </div>
      </div>
    </div>

    <div v-else class="solutions-view__grid">
      <div class="solutions-view__product-card solutions-view__product-card--recommended">
        <div class="solutions-view__product-card-badge">
          Рекомендовано для кейса станков
        </div>
        <div>
          <div class="solutions-view__product-card-meta">
            <span class="type">Инвестиционный</span>
            <span class="speed">Под проект</span>
          </div>
          <h3 class="solutions-view__product-card-title font-heading">Кредит на развитие бизнеса</h3>
          <p class="solutions-view__product-card-desc">
            Финансирование приобретения ЧПУ-оборудования и модернизации мебельного цеха на сумму 3 500 000 ₽.
          </p>
          <div class="solutions-view__product-card-params">
            <div class="param-row">
              <span class="param-label">Ставка годовых:</span>
              <span class="param-value">14.9%</span>
            </div>
            <div class="param-row">
              <span class="param-label">Срок кредита:</span>
              <span class="param-value">36 месяцев</span>
            </div>
            <div class="param-row">
              <span class="param-label">Плановый ежемесяч. платеж:</span>
              <span class="param-value">121 280 ₽</span>
            </div>
            <div class="param-row">
              <span class="param-label">Окупаемость проекта:</span>
              <span class="text-alfa-green-500 font-semibold">22 месяца</span>
            </div>
            <div class="param-row">
              <span class="param-label">Влияние на DSR:</span>
              <span class="text-alfa-green-500 font-semibold">В безопасной зоне (32%)</span>
            </div>
          </div>
        </div>
        <div class="solutions-view__product-card-footer">
          <button @click="selectGrowthCredit" class="btn-alfa-primary w-full" :disabled="growthSubmitting">
            {{ growthSubmitting ? 'Отправка...' : 'Подать заявку на кредит развития' }}
          </button>
          <div class="text-center text-[10px] text-alfa-neutral-500 mt-1.5 font-num">Предварительное одобрение онлайн</div>
        </div>
      </div>

      <div class="solutions-view__product-card">
        <div>
          <div class="solutions-view__product-card-meta">
            <span class="type">Лизинг техники</span>
            <span class="text-xs text-alfa-neutral-500">Налоговые льготы</span>
          </div>
          <h3 class="solutions-view__product-card-title font-heading">Альфа-Лизинг оборудования</h3>
          <p class="solutions-view__product-card-desc">
            Приобретение оборудования в лизинг с уменьшением налога на прибыль и возвратом НДС до 20%.
          </p>
          <div class="solutions-view__product-card-params">
            <div class="param-row">
              <span class="param-label">Авансовый платеж:</span>
              <span class="param-value">от 10%</span>
            </div>
            <div class="param-row">
              <span class="param-label">Срок договора:</span>
              <span class="param-value">до 60 месяцев</span>
            </div>
            <div class="param-row">
              <span class="param-label">Экономия на налогах:</span>
              <span class="text-alfa-green-500 font-semibold">до 40% (НДС + прибыль)</span>
            </div>
            <div class="param-row">
              <span class="param-label">Обеспечение:</span>
              <span class="text-alfa-green-500 font-semibold">Сам предмет лизинга</span>
            </div>
            <div class="param-row">
              <span class="param-label">Влияние на DSR:</span>
              <span class="text-alfa-green-500 font-semibold">Минимальное</span>
            </div>
          </div>
        </div>
        <div class="solutions-view__product-card-footer">
          <button @click="selectGrowthCredit" class="btn-alfa-secondary w-full">
            Узнать расчет лизинга
          </button>
          <div class="text-center text-[10px] text-alfa-neutral-500 mt-1.5 font-num">Оформление через онлайн-кабинет</div>
        </div>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/SolutionsView.scss"></style>
