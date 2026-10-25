<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { useCabinetState } from '../composables/useCabinetState'
import { formatSignedMoney } from '../utils/formatters'

interface Scenario {
  id: string
  name: string
  type: 'INCOME' | 'EXPENSE'
  direction: 'CREDIT' | 'DEBIT'
  category: string
  amount: number
  title: string
  counterpartyName: string
  reference: string
  bindingFields: string[]
}

const { activeTab, refreshDashboard } = useCabinetState()
const scenarios = ref<Scenario[]>([])
const activeId = ref('contract')
const loading = ref(true)
const running = ref(false)
const error = ref('')
const result = ref<any>(null)
const creationMode = ref<'pair' | 'bank'>('pair')
const systemDate = ref('2026-10-21')
const clockSaving = ref(false)
const clockMessage = ref('')
const riskRunning = ref('')
const riskMessage = ref('')

const riskScenarios = [
  { id: 'critical', label: 'Критический дефицит', code: 'CRITICAL_DEFICIT' },
  { id: 'dependent', label: 'Зависимость от поступлений', code: 'INFLOW_DEPENDENT' },
  { id: 'low_reserve', label: 'Низкий резерв', code: 'LOW_RESERVE' },
  { id: 'growth', label: 'Готовность к развитию', code: 'READY_FOR_GROWTH' },
  { id: 'normal', label: 'Сбросить сценарии', code: 'Без сценарных операций' },
]

const form = reactive({
  potentialDate: '2026-10-24',
  bankDate: '2026-10-24',
  amount: 0,
  title: '',
  counterpartyName: '',
  reference: '',
  autoMatch: true,
})

const activeScenario = computed(() => scenarios.value.find((item) => item.id === activeId.value))
const signedAmount = computed(() => (activeScenario.value?.type === 'INCOME' ? form.amount : -form.amount))

function applyScenario(item: Scenario) {
  activeId.value = item.id
  form.amount = item.amount
  form.title = item.title
  form.counterpartyName = item.counterpartyName
  form.reference = item.reference
  result.value = null
  error.value = ''
}

async function loadScenarios() {
  try {
    const [scenarioResponse, clockResponse] = await Promise.all([
      api.getSimulationScenarios(),
      api.getSimulationClock(),
    ])
    scenarios.value = scenarioResponse.items
    systemDate.value = clockResponse.currentDate
    form.potentialDate = systemDate.value
    form.bankDate = systemDate.value
    if (scenarios.value.length) applyScenario(scenarios.value[0])
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : 'Не удалось загрузить сценарии'
  } finally {
    loading.value = false
  }
}

async function applySystemDate() {
  clockSaving.value = true
  clockMessage.value = ''
  error.value = ''
  try {
    const response = await api.setSimulationClock(systemDate.value)
    form.potentialDate = response.currentDate
    form.bankDate = response.currentDate
    clockMessage.value = `Текущая дата приложения: ${new Intl.DateTimeFormat('ru-RU').format(new Date(`${response.currentDate}T00:00:00`))}`
    await refreshDashboard()
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : 'Не удалось изменить текущую дату'
  } finally {
    clockSaving.value = false
  }
}

async function runSimulation() {
  if (!activeScenario.value) return
  running.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await api.runSimulation({
      scenario: activeId.value,
      ...form,
      createPotential: creationMode.value === 'pair',
    })
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : 'Симуляция не выполнена'
  } finally {
    running.value = false
  }
}

async function applyRiskScenario(level: string) {
  riskRunning.value = level
  riskMessage.value = ''
  error.value = ''
  try {
    const response = await api.applyRiskScenario(level as any)
    await refreshDashboard()
    riskMessage.value =
      level === 'normal'
        ? 'Сценарные операции удалены. Показан реальный расчёт.'
        : `Созданы операции. Расчёт: ${response.actualAlarmLevel || response.forecast?.alarmLevel}`
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : 'Не удалось применить уровень тревоги'
  } finally {
    riskRunning.value = ''
  }
}

function close() {
  activeTab.value = 'radar'
}

function openTransactions() {
  activeTab.value = 'transactions'
}

onMounted(loadScenarios)
</script>

<template>
  <div class="simulation-modal" role="dialog" aria-modal="true" aria-labelledby="simulation-title" @click.self="close">
    <section class="simulation-modal__card">
      <header class="simulation-modal__header">
        <div>
          <h2 id="simulation-title">Симуляция сверки платежей</h2>
          <span>Создайте потенциал и банковский факт, затем проверьте автопривязку.</span>
        </div>
        <button type="button" aria-label="Закрыть" @click="close">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </header>

      <div v-if="loading" class="simulation-modal__state">
        Загружаем сценарии…
      </div>

      <div v-else class="simulation-modal__body">
        <section class="simulation-clock">
          <div>
            <strong>Дата системы</strong>
            <span>Расчёт прогнозного баланса и сверка операций на выбранную дату.</span>
          </div>
          <label>
            <input v-model="systemDate" type="date" />
            <button type="button" :disabled="clockSaving" @click="applySystemDate">
              {{ clockSaving ? 'Пересчитываем…' : 'Перейти к дате' }}
            </button>
          </label>
          <small v-if="clockMessage">{{ clockMessage }}</small>
        </section>

        <section class="simulation-risk">
          <div class="simulation-risk__heading">
            <strong>Демонстрация уровней тревоги</strong>
            <span>Backend создаёт временные банковские и потенциальные операции, затем заново рассчитывает риск.</span>
          </div>
          <div class="simulation-risk__buttons">
            <button
              v-for="item in riskScenarios"
              :key="item.id"
              type="button"
              :class="item.id === 'normal' && 'is-normal'"
              :disabled="Boolean(riskRunning)"
              @click="applyRiskScenario(item.id)"
            >
              <strong>{{ riskRunning === item.id ? 'Применяем…' : item.label }}</strong>
              <small>{{ item.code }}</small>
            </button>
          </div>
          <p v-if="riskMessage">{{ riskMessage }}</p>
        </section>

        <nav class="simulation-mode" aria-label="Режим создания">
          <button
            type="button"
            :class="creationMode === 'pair' && 'is-active'"
            @click="creationMode = 'pair'; result = null"
          >
            Создать потенциал + факт
          </button>
          <button
            type="button"
            :class="creationMode === 'bank' && 'is-active'"
            @click="creationMode = 'bank'; result = null"
          >
            Добавить только банковскую
          </button>
        </nav>

        <nav class="simulation-tabs" aria-label="Сценарии симуляции">
          <button
            v-for="scenario in scenarios"
            :key="scenario.id"
            type="button"
            :class="activeId === scenario.id && 'is-active'"
            @click="applyScenario(scenario)"
          >
            {{ scenario.name }}
          </button>
        </nav>

        <div v-if="activeScenario" :class="['simulation-grid', creationMode === 'bank' && 'is-bank-only']">
          <article v-if="creationMode === 'pair'" class="simulation-operation simulation-operation--potential">
            <div class="simulation-operation__top">
              <span>Плановый платёж</span>
              <b>{{ activeScenario.type === 'INCOME' ? 'Потенциальный +' : 'Потенциальный −' }}</b>
            </div>
            <label>
              Название
              <input v-model="form.title" />
            </label>
            <div class="simulation-form-row">
              <label>
                Дата плана
                <input v-model="form.potentialDate" type="date" />
              </label>
              <label>
                Сумма
                <input v-model.number="form.amount" type="number" min="1" />
              </label>
            </div>
            <label>
              {{ activeScenario.id === 'loan' ? 'Банк' : 'Контрагент' }}
              <input v-model="form.counterpartyName" />
            </label>
            <label>
              {{ activeScenario.bindingFields[0] }}
              <input v-model="form.reference" />
            </label>
            <div class="simulation-operation__amount" :class="signedAmount > 0 && 'is-positive'">
              {{ formatSignedMoney(signedAmount) }}
            </div>
          </article>

          <div v-if="creationMode === 'pair'" class="simulation-link">
            <span>→</span>
            <small>поиск связи</small>
          </div>

          <article class="simulation-operation simulation-operation--bank">
            <div class="simulation-operation__top">
              <span>Банковская проводка</span>
              <b>{{ activeScenario.direction === 'CREDIT' ? 'Поступление' : 'Списание' }}</b>
            </div>
            <dl>
              <div>
                <dt>Назначение</dt>
                <dd>{{ form.title }}, {{ form.reference }}</dd>
              </div>
              <div>
                <dt>Дата появления факта</dt>
                <dd>
                  <input
                    v-model="form.bankDate"
                    type="date"
                    aria-label="Дата появления банковской операции"
                  />
                </dd>
              </div>
              <div>
                <dt>Контрагент</dt>
                <dd>{{ form.counterpartyName }}</dd>
              </div>
              <div>
                <dt>Категория</dt>
                <dd>{{ activeScenario.category }}</dd>
              </div>
              <div>
                <dt>Источник</dt>
                <dd>BANK_SIMULATION</dd>
              </div>
            </dl>
            <div class="simulation-operation__amount" :class="signedAmount > 0 && 'is-positive'">
              {{ formatSignedMoney(signedAmount) }}
            </div>
          </article>
        </div>

        <div v-if="activeScenario" class="simulation-rules">
          <strong>
            {{ creationMode === 'pair' ? 'Параметры связи:' : 'Поиск среди существующих потенциалов:' }}
          </strong>
          <span v-for="field in activeScenario.bindingFields" :key="field">{{ field }}</span>
        </div>

        <label class="simulation-toggle">
          <input v-model="form.autoMatch" type="checkbox" />
          <span>
            <strong>Автоматически связать при уверенном совпадении</strong>
            <small>Порог рекомендации — 65%. Без флажка записи появятся в журнале для ручной сверки.</small>
          </span>
        </label>

        <div v-if="result" :class="['simulation-result', result.autoMatched ? 'is-success' : 'is-review']">
          <div>
            <strong>
              {{
                result.autoMatched
                  ? 'Автопривязка сработала'
                  : result.candidate
                  ? 'Кандидат найден — нужна проверка'
                  : 'Банковская операция добавлена'
              }}
            </strong>
            <span v-if="result.candidate">
              Совпадение {{ result.candidate.score }}%: {{ result.candidate.reasons.join(', ') }}
            </span>
            <span v-else>
              Среди активных потенциалов подходящей записи нет.
            </span>
          </div>
          <button type="button" @click="openTransactions">
            Открыть операции
          </button>
        </div>

        <p v-if="error" class="simulation-modal__error">{{ error }}</p>
      </div>

      <footer class="simulation-modal__footer">
        <button type="button" class="is-secondary" @click="close">
          Закрыть
        </button>
        <button
          type="button"
          :disabled="loading || running || !form.amount"
          @click="runSimulation"
        >
          {{
            running
              ? 'Запускаем…'
              : creationMode === 'bank'
              ? 'Добавить банковскую операцию'
              : 'Добавить факт и проверить'
          }}
        </button>
      </footer>
    </section>
  </div>
</template>

<style lang="scss" src="@/styles/SimulationModal.scss"></style>
