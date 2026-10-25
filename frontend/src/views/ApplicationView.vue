<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { api } from '../api'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeTab,
  overdraftAmount,
  overdraftTerm,
  companyData,
  balancesData,
  cashFlowHistory,
  startExpressApplication,
  submitCurrentApplication,
  activeApplication,
  currentApplicationId,
  toast
} = useCabinetState()

const agreeBki = ref(true)
const sending = ref(false)
const requestedAmount = ref(Number(activeApplication.value?.requestedAmount || activeApplication.value?.amount || overdraftAmount.value))
const justification = ref(String(activeApplication.value?.purposeDescription || 'Покрытие потребности, выявленной анализом денежного потока'))
const uidFallback = 'ALFA-EXP-2026-9042'

watch(
  () => activeApplication.value,
  (app) => {
    if (app) {
      if (app.requestedAmount || app.amount) {
        requestedAmount.value = Number(app.requestedAmount || app.amount)
      }
      if (app.purposeDescription) {
        justification.value = String(app.purposeDescription)
      }
    }
  },
  { immediate: true }
)

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

const monthlyInflow = computed(() => {
  if (cashFlowHistory.value && cashFlowHistory.value.length > 0) {
    const totalIncome = cashFlowHistory.value.reduce((acc, p) => acc + (p.income || 0), 0)
    return Math.round(totalIncome / cashFlowHistory.value.length)
  }
  const delta = Number(balancesData.value.monthDelta || 0)
  return Math.abs(delta) || 1200000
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
    if (!currentApplicationId.value) await startExpressApplication()
    await api.patchApplication(currentApplicationId.value!, {
      amount: requestedAmount.value,
      purposeDescription: justification.value,
    })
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

      <div class="application-view__product-plate">
        <div class="application-view__product-plate-main">
          <div class="application-view__product-plate-icon">
            <svg class="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
              <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z" />
            </svg>
          </div>
          <div>
            <div class="application-view__product-plate-eyebrow">Выбранный продукт</div>
            <div class="application-view__product-plate-title">
              {{ activeApplication?.productName || 'Финансирование' }} на {{ formatAmount(requestedAmount) }}
            </div>
          </div>
        </div>
        <div class="application-view__product-plate-conditions">
          <div class="label">Параметры финансирования</div>
          <div class="value">Срок: {{ activeApplication?.termMonths || 1 }} мес. · предварительные условия из каталога банка</div>
        </div>
      </div>

      <div class="application-view__form-grid mt-4">
        <div class="application-view__field"><label class="application-view__field-label">Запрашиваемая сумма</label><div class="application-view__field-control"><input v-model.number="requestedAmount" type="number" min="1" class="value w-full bg-transparent outline-none" /></div></div>
        <div class="application-view__field"><label class="application-view__field-label">Обоснование потребности</label><div class="application-view__field-control"><input v-model="justification" class="value w-full bg-transparent outline-none" /></div></div>
      </div>

      <div class="application-view__form-grid">
        <div class="application-view__field">
          <label class="application-view__field-label">Наименование (ЕГРЮЛ)</label>
          <div class="application-view__field-control">
            <span class="value">{{ companyData.name || 'ООО «Северная чашка»' }}</span>
            <span class="application-view__status-badge">
              <svg class="w-3 h-3" viewBox="0 0 12 12" fill="none"><path d="M2.5 6.5L4.5 8.5L9.5 3.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
              ФНС
            </span>
          </div>
        </div>

        <div class="application-view__field">
          <label class="application-view__field-label">ИНН / КПП</label>
          <div class="application-view__field-control">
            <span class="value font-num">{{ companyData.inn || '5401234567' }} / {{ companyData.kpp || '540101001' }}</span>
            <span class="application-view__status-badge">
              <svg class="w-3 h-3" viewBox="0 0 12 12" fill="none"><path d="M2.5 6.5L4.5 8.5L9.5 3.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
              Проверен
            </span>
          </div>
        </div>

        <div class="application-view__field">
          <label class="application-view__field-label">ОГРН</label>
          <div class="application-view__field-control">
            <span class="value font-num">{{ companyData.ogrn || '1155476012345' }}</span>
            <span class="application-view__status-badge">
              <svg class="w-3 h-3" viewBox="0 0 12 12" fill="none"><path d="M2.5 6.5L4.5 8.5L9.5 3.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
              Действует
            </span>
          </div>
        </div>

        <div class="application-view__field">
          <label class="application-view__field-label">Генеральный директор</label>
          <div class="application-view__field-control">
            <span class="value">{{ companyData.ceo || 'Соколов Алексей Сергеевич' }}</span>
            <span class="application-view__status-badge">
              <svg class="w-3 h-3" viewBox="0 0 12 12" fill="none"><path d="M2.5 6.5L4.5 8.5L9.5 3.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
              Паспорт РФ
            </span>
          </div>
        </div>

        <div class="application-view__field">
          <label class="application-view__field-label">Расчетный счет зачисления</label>
          <div class="application-view__field-control">
            <span class="value font-num">{{ companyData.accountNumber || '40702810900000004821' }}</span>
            <span class="application-view__status-badge">
              <svg class="w-3 h-3" viewBox="0 0 12 12" fill="none"><path d="M2.5 6.5L4.5 8.5L9.5 3.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
              Альфа-Банк
            </span>
          </div>
        </div>

        <div class="application-view__field">
          <label class="application-view__field-label">Среднемесячные поступления</label>
          <div class="application-view__field-control">
            <span class="value font-num font-semibold">{{ formatAmount(monthlyInflow) }} / мес</span>
            <span class="application-view__status-badge">
              <svg class="w-3 h-3" viewBox="0 0 12 12" fill="none"><path d="M2.5 6.5L4.5 8.5L9.5 3.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
              Выписка
            </span>
          </div>
        </div>
      </div>

      <div class="application-view__consent-plate">
        <label class="application-view__consent-label">
          <input v-model="agreeBki" type="checkbox" class="application-view__checkbox" />
          <span class="application-view__consent-text">
            Подтверждаю актуальность сведений об организации и выражаю согласие на получение отчета из Бюро кредитных историй (БКИ).
          </span>
        </label>
        <div class="application-view__consent-subnote">
          <svg class="w-3.5 h-3.5 text-[#898991] shrink-0" viewBox="0 0 16 16" fill="currentColor">
            <path fill-rule="evenodd" clip-rule="evenodd" d="M8 1.5C5.51472 1.5 3.5 3.51472 3.5 6V7.25C2.80964 7.25 2.25 7.80964 2.25 8.5V13.5C2.25 14.1904 2.80964 14.75 3.5 14.75H12.5C13.1904 14.75 13.75 14.1904 13.75 13.5V8.5C13.75 7.80964 13.1904 7.25 12.5 7.25V6C12.5 3.51472 10.4853 1.5 8 1.5ZM5 6C5 4.34315 6.34315 3 8 3C9.65685 3 11 4.34315 11 6V7.25H5V6ZM8 9.5C8.55228 9.5 9 9.94772 9 10.5C9 10.8299 8.84076 11.1226 8.59473 11.3039L8.85 12.5H7.15L7.40527 11.3039C7.15924 11.1226 7 10.8299 7 10.5C7 9.94772 7.44772 9.5 8 9.5Z"/>
          </svg>
          <span>Банковские данные компании защищены и переданы через доверенную сессию Альфа-Бизнес.</span>
        </div>
      </div>

      <div class="application-view__actions">
        <div class="application-view__scoring-note">
          <span class="application-view__speed-badge">
            <svg class="w-3.5 h-3.5" viewBox="0 0 14 14" fill="currentColor"><path d="M7.7 1L2 8.2h4.2L5.6 13 12 5.8H7.7L7.7 1z"/></svg>
            &lt; 45 секунд
          </span>
          <span class="text">Автоматическое скоринг-решение кредитного конвейера</span>
        </div>
        <button
          @click="dispatchToConveyor"
          class="btn-alfa-accent application-view__btn-submit"
          :disabled="sending || !agreeBki"
        >
          <svg v-if="sending" class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
          {{ sending ? 'Отправка...' : 'Отправить заявку на скоринг' }}
        </button>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ApplicationView.scss"></style>
