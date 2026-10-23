<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'
import InfoTooltip from '../components/InfoTooltip.vue'

const {
  activeTab,
  activeScenario,
  overdraftAmount,
  overdraftTerm,
  showExpressModal,
  toggleFactoring,
  toggleSplit,
  setScenario,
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
  if (overdraftAmount.value === 860_000 && overdraftTerm.value === 30) return '~10 240 ₽'
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

async function setMode(next: 'stability' | 'growth') {
  mode.value = next
  await setScenario(next === 'growth' ? 'growth' : 'gap')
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

          <button @click="activeTab = 'radar'" class="solutions-view__header-btn-back">
            ← К дашборду
          </button>
        </div>
      </div>
    </div>

    <div v-if="mode === 'stability'" class="solutions-view__grid">
      <div class="solutions-view__product-card">
        <div class="solutions-view__product-card-badge" style="background:#E8F8EF;color:#01A53D">
          Переплата 0 ₽
        </div>
        <div>
          <div class="solutions-view__product-card-meta">
            <span class="type">Календарь платежей</span>
            <span class="speed">Без банка</span>
          </div>
          <h3 class="solutions-view__product-card-title font-heading">Перенос платежа поставщику</h3>
          <p class="solutions-view__product-card-desc">
            Договорное дробление / перенос оплаты ООО «Продукт-Сибирь» с пика 28 октября на 15 ноября.
          </p>
          <div class="solutions-view__product-card-params">
            <div class="param-row param-row--highlight">
              <span class="param-label">Переплата:</span>
              <span class="param-value text-alfa-green-500">0 ₽</span>
            </div>
            <div class="param-row">
              <span class="param-label">Влияние на DSR <InfoTooltip text="Доля выплат по кредитам от выручки (безопасный уровень до 35%)" />:</span>
              <span class="text-alfa-green-500 font-semibold">Не изменяет</span>
            </div>
          </div>
        </div>
        <div class="solutions-view__product-card-footer">
          <button @click="toggleSplit(); activeTab = 'radar'" class="btn-alfa-secondary w-full">
            Применить перенос
          </button>
        </div>
      </div>

      <div class="solutions-view__product-card">
        <div>
          <div class="solutions-view__product-card-meta">
            <span class="type">Без кредитной нагрузки</span>
            <span class="speed">Без долга на балансе</span>
          </div>
          <h3 class="solutions-view__product-card-title font-heading">Альфа-Факторинг <InfoTooltip text="Получение денег за поставленный товар до оплаты покупателем" /></h3>
          <p class="solutions-view__product-card-desc">
            Уступка дебиторки ООО «Вектор-Снаб» (750 000 ₽) — деньги до пика выплат.
          </p>
          <div class="solutions-view__product-card-params">
            <div class="param-row param-row--highlight">
              <span class="param-label">Комиссия:</span>
              <span class="param-value">~12 000 ₽</span>
            </div>
            <div class="param-row">
              <span class="param-label">Нагрузка на баланс:</span>
              <span class="text-alfa-green-500 font-semibold">0% (не кредит)</span>
            </div>
          </div>
        </div>
        <div class="solutions-view__product-card-footer">
          <button @click="toggleFactoring(); activeTab = 'radar'" class="btn-alfa-secondary w-full">
            Уступить в факторинг
          </button>
        </div>
      </div>

      <div class="solutions-view__product-card solutions-view__product-card--recommended">
        <div class="solutions-view__product-card-badge">
          Рекомендация Альфа-Банка
        </div>
        <div>
          <div class="solutions-view__product-card-meta">
            <span class="type">Кредитный инструмент</span>
            <span class="speed">За 1 минуту</span>
          </div>
          <h3 class="solutions-view__product-card-title font-heading">Овердрафт «Экспресс»</h3>
          <p class="solutions-view__product-card-desc">
            Предодобренный лимит с автопокрытием дефицита и погашением при поступлениях на р/с.
          </p>
          <div class="solutions-view__product-card-params">
            <div class="param-row">
              <span class="param-label">Ставка годовых:</span>
              <span class="param-value">14.5%</span>
            </div>
            <div class="param-row">
              <span class="param-label">Срок пользования:</span>
              <span class="param-value">{{ overdraftTerm }} дней</span>
            </div>
            <div class="param-row param-row--highlight">
              <span class="param-label">Переплата за период:</span>
              <span class="param-value">{{ costOverdraft }}</span>
            </div>
            <div class="param-row">
              <span class="param-label">Обеспечение:</span>
              <span class="text-alfa-green-500 font-semibold">Не требуется</span>
            </div>
          </div>
        </div>
        <div class="solutions-view__product-card-footer">
          <div class="text-center text-[10px] text-alfa-neutral-500 mb-2 font-num">Реквизиты заполняются автоматически</div>
          <button @click="showExpressModal = true" class="btn-alfa-primary w-full">
            Подать запрос на овердрафт
          </button>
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
              <span class="param-label">Влияние на DSR <InfoTooltip text="Доля выплат по кредитам от выручки (безопасный уровень до 35%)" />:</span>
              <span class="text-alfa-green-500 font-semibold">В безопасной зоне (32%)</span>
            </div>
          </div>
        </div>
        <div class="solutions-view__product-card-footer">
          <div class="text-center text-[10px] text-alfa-neutral-500 mb-2 font-num">Предварительное одобрение онлайн</div>
          <button @click="selectGrowthCredit" class="btn-alfa-primary w-full" :disabled="growthSubmitting">
            {{ growthSubmitting ? 'Отправка...' : 'Подать заявку на кредит развития' }}
          </button>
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
              <span class="param-label">Влияние на DSR <InfoTooltip text="Доля выплат по кредитам от выручки (безопасный уровень до 35%)" />:</span>
              <span class="text-alfa-green-500 font-semibold">Минимальное</span>
            </div>
          </div>
        </div>
        <div class="solutions-view__product-card-footer">
          <div class="text-center text-[10px] text-alfa-neutral-500 mb-2 font-num">Оформление через онлайн-кабинет</div>
          <button @click="selectGrowthCredit" class="btn-alfa-secondary w-full">
            Узнать расчет лизинга
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/SolutionsView.scss"></style>
