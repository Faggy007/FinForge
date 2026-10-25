<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'

type OperationKind = 'bank' | 'potential-income' | 'potential-expense'

interface OperationRow {
  id: string
  rawId: string
  date: string
  title: string
  counterparty: string
  amount: number
  kind: OperationKind
  category: string
  source: string
  account: string
  accountNumber: string
  accountId: string
  currency: string
  direction: string
  matchStatus: string
  matchedAmount: number
  requirement: string
  flexibility: string
  editable: boolean
}

interface MatchCandidate {
  transactionId: string
  bookingDate: string
  amount: number
  title: string
  counterpartyName?: string
  score: number
  recommended: boolean
  reasons: string[]
}

const operations = ref<OperationRow[]>([])
const loading = ref(true)
const error = ref('')
const activeFilter = ref<'all' | OperationKind>('all')
const search = ref('')
const selectedPotential = ref<OperationRow | null>(null)
const matchCandidates = ref<MatchCandidate[]>([])
const selectedTransactionId = ref('')
const candidatesLoading = ref(false)
const matching = ref(false)
const matchError = ref('')
const selectedOperation = ref<OperationRow | null>(null)
const detailSaving = ref(false)
const detailError = ref('')
const detailForm = reactive({ title: '', date: '', amount: 0, counterparty: '', category: '' })

const filters: Array<{ id: 'all' | OperationKind; label: string }> = [
  { id: 'all', label: 'Все' },
  { id: 'bank', label: 'Из банка' },
  { id: 'potential-income', label: 'Потенциальный +' },
  { id: 'potential-expense', label: 'Потенциальный −' },
]

const filteredOperations = computed(() => {
  const query = search.value.trim().toLocaleLowerCase('ru-RU')
  return operations.value.filter((item) => {
    if (activeFilter.value !== 'all' && item.kind !== activeFilter.value) return false
    if (!query) return true
    return [item.title, item.counterparty, item.category, item.source, item.account]
      .join(' ')
      .toLocaleLowerCase('ru-RU')
      .includes(query)
  })
})

const stats = computed(() => {
  const bank = operations.value.filter((item) => item.kind === 'bank')
  const potentialIncome = operations.value.filter((item) => item.kind === 'potential-income')
  const potentialExpense = operations.value.filter((item) => item.kind === 'potential-expense')
  return {
    bankCount: bank.length,
    bankNet: bank.reduce((sum, item) => sum + item.amount, 0),
    incomeCount: potentialIncome.length,
    incomeTotal: potentialIncome.reduce((sum, item) => sum + item.amount, 0),
    expenseCount: potentialExpense.length,
    expenseTotal: potentialExpense.reduce((sum, item) => sum + Math.abs(item.amount), 0),
  }
})

function formatMoney(value: number) {
  const sign = value > 0 ? '+' : value < 0 ? '−' : ''
  return `${sign}${new Intl.NumberFormat('ru-RU').format(Math.abs(value))} ₽`
}

function formatDate(value: string) {
  if (!value) return '—'
  return new Intl.DateTimeFormat('ru-RU', { day: '2-digit', month: 'short', year: 'numeric' })
    .format(new Date(`${value.slice(0, 10)}T00:00:00`))
    .replace('.', '')
}

function kindLabel(kind: OperationKind) {
  if (kind === 'bank') return 'Банк'
  if (kind === 'potential-income') return 'Потенциальный +'
  return 'Потенциальный −'
}

function maskAccount(value?: string) {
  if (!value) return '—'
  return `•••• ${value.slice(-4)}`
}

async function loadOperations() {
  loading.value = true
  error.value = ''
  try {
    const [ledger, calendar] = await Promise.all([
      api.getLedgerTransactions(),
      api.getCashFlowEvents(),
    ])
    const accounts = new Map((ledger.accounts || []).map((item: any) => [item.accountId, item.accountNumber]))
    const bankRows: OperationRow[] = (ledger.items || []).map((item: any) => ({
      id: `bank-${item.transactionId}`,
      rawId: item.transactionId,
      date: item.bookingDate,
      title: item.title || item.purpose || 'Банковская операция',
      counterparty: item.counterparty?.name || item.counterpartyName || '—',
      amount: item.direction === 'CREDIT' ? Number(item.amount?.value || 0) : -Number(item.amount?.value || 0),
      kind: 'bank',
      category: item.category || 'OTHER',
      source: item.source || 'BANK_STATEMENT',
      account: maskAccount(accounts.get(item.accountId) as string | undefined),
      accountNumber: String(accounts.get(item.accountId) || ''),
      accountId: item.accountId || '',
      currency: item.amount?.currency || 'RUB',
      direction: item.direction || '',
      matchStatus: 'Исполнен',
      matchedAmount: 0,
      requirement: '',
      flexibility: '',
      editable: false,
    }))
    const potentialRows: OperationRow[] = (calendar.items || [])
      .filter((item: any) => !['MATCHED', 'CANCELLED'].includes(item.matchStatus))
      .map((item: any) => ({
      id: `event-${item.id}`,
      rawId: item.id,
      date: item.date,
      title: item.title || item.name || 'Плановая операция',
      counterparty: item.counterpartyName || item.subtitle || '—',
      amount: item.type === 'INCOME'
        ? Number(item.amount || 0) - Number(item.matchedAmount || 0)
        : -(Number(item.amount || 0) - Number(item.matchedAmount || 0)),
      kind: item.type === 'INCOME' ? 'potential-income' : 'potential-expense',
      category: item.category || 'OTHER',
      source: item.source || 'USER',
      account: '—',
      accountNumber: '',
      accountId: '',
      currency: item.currency || 'RUB',
      direction: item.type || '',
      matchStatus: item.paymentStatusLabel || item.matchStatus || 'POTENTIAL',
      matchedAmount: Number(item.matchedAmount || 0),
      requirement: item.requirement || 'PLANNED',
      flexibility: item.flexibility || 'MOVABLE',
      editable: true,
      }))
    operations.value = [...bankRows, ...potentialRows].sort((a, b) =>
      b.date.localeCompare(a.date) || a.title.localeCompare(b.title, 'ru')
    )
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : 'Не удалось загрузить операции'
  } finally {
    loading.value = false
  }
}

function openDetails(item: OperationRow) {
  selectedOperation.value = item
  detailError.value = ''
  detailForm.title = item.title
  detailForm.date = item.date.slice(0, 10)
  detailForm.amount = Math.abs(item.amount)
  detailForm.counterparty = item.counterparty === '—' ? '' : item.counterparty
  detailForm.category = item.category
}

function closeDetails() {
  if (!detailSaving.value) selectedOperation.value = null
}

async function savePotential() {
  const item = selectedOperation.value
  if (!item || item.kind === 'bank' || !item.editable) return
  detailSaving.value = true
  detailError.value = ''
  try {
    await api.updateCashFlowEvent(item.rawId, {
      title: detailForm.title,
      date: detailForm.date,
      amount: Math.abs(Number(detailForm.amount)),
      counterpartyName: detailForm.counterparty,
      category: detailForm.category,
    })
    selectedOperation.value = null
    await loadOperations()
  } catch (caught) {
    detailError.value = caught instanceof Error ? caught.message : 'Не удалось сохранить потенциал'
  } finally {
    detailSaving.value = false
  }
}

function matchFromDetails() {
  const item = selectedOperation.value
  if (!item || item.kind === 'bank') return
  selectedOperation.value = null
  openPotential(item)
}

async function openPotential(item: OperationRow) {
  if (item.kind === 'bank') return
  selectedPotential.value = item
  matchCandidates.value = []
  selectedTransactionId.value = ''
  matchError.value = ''
  candidatesLoading.value = true
  try {
    const response = await api.getCashFlowMatchCandidates(item.rawId)
    matchCandidates.value = response.items || []
    selectedTransactionId.value = matchCandidates.value.find((candidate) => candidate.recommended)?.transactionId
      || matchCandidates.value[0]?.transactionId
      || ''
  } catch (caught) {
    matchError.value = caught instanceof Error ? caught.message : 'Не удалось найти банковские операции'
  } finally {
    candidatesLoading.value = false
  }
}

function closeMatch() {
  if (matching.value) return
  selectedPotential.value = null
}

async function confirmMatch() {
  if (!selectedPotential.value || !selectedTransactionId.value) return
  matching.value = true
  matchError.value = ''
  try {
    await api.matchCashFlowEvent(selectedPotential.value.rawId, selectedTransactionId.value)
    selectedPotential.value = null
    await loadOperations()
  } catch (caught) {
    matchError.value = caught instanceof Error ? caught.message : 'Не удалось связать операции'
  } finally {
    matching.value = false
  }
}

onMounted(loadOperations)
</script>

<template>
  <section class="transactions-view">
    <header class="transactions-view__header">
      <div>
        <h2>Все операции</h2>
        <p>Факт из банковской выписки и будущие движения платежного календаря в одном месте.</p>
      </div>
      <button class="transactions-view__refresh" type="button" :disabled="loading" @click="loadOperations">
        {{ loading ? 'Обновляем…' : 'Обновить' }}
      </button>
    </header>

    <div class="transactions-view__stats">
      <article class="transactions-stat transactions-stat--bank">
        <span>Из банка</span>
        <strong>{{ stats.bankCount }}</strong>
        <small>Чистый поток: {{ formatMoney(stats.bankNet) }}</small>
      </article>
      <article class="transactions-stat transactions-stat--income">
        <span>Потенциальный +</span>
        <strong>{{ formatMoney(stats.incomeTotal) }}</strong>
        <small>{{ stats.incomeCount }} ожидаемых поступлений</small>
      </article>
      <article class="transactions-stat transactions-stat--expense">
        <span>Потенциальный −</span>
        <strong>{{ formatMoney(-stats.expenseTotal) }}</strong>
        <small>{{ stats.expenseCount }} будущих списаний</small>
      </article>
    </div>

    <div class="transactions-view__panel">
      <div class="transactions-view__toolbar">
        <div class="transactions-view__filters" role="tablist" aria-label="Тип операции">
          <button
            v-for="filter in filters"
            :key="filter.id"
            type="button"
            :class="['transactions-view__filter', activeFilter === filter.id && 'is-active']"
            @click="activeFilter = filter.id"
          >
            {{ filter.label }}
          </button>
        </div>
        <label class="transactions-view__search">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg>
          <input v-model="search" type="search" placeholder="Контрагент, назначение, категория" />
        </label>
      </div>

      <div v-if="error" class="transactions-view__state transactions-view__state--error">
        <span>{{ error }}</span>
        <button type="button" @click="loadOperations">Повторить</button>
      </div>
      <div v-else-if="loading" class="transactions-view__state">Загружаем операции…</div>
      <div v-else-if="filteredOperations.length === 0" class="transactions-view__state">По выбранным условиям операций нет.</div>

      <div v-else class="transactions-view__table-wrap">
        <table class="transactions-view__table">
          <thead><tr><th>Дата</th><th>Тип</th><th>Операция</th><th>Категория</th><th>Счет</th><th>Сумма</th><th></th></tr></thead>
          <tbody>
            <tr v-for="item in filteredOperations" :key="item.id" class="is-clickable" @click="openDetails(item)">
              <td class="date-cell">{{ formatDate(item.date) }}</td>
              <td><span :class="['operation-kind', `operation-kind--${item.kind}`]">{{ kindLabel(item.kind) }}</span></td>
              <td class="operation-cell"><strong>{{ item.title }}</strong><span>{{ item.counterparty ? (item.counterparty + ", " + item.source) : item.source }}</span></td>
              <td><span class="category-pill">{{ item.category }}</span></td>
              <td class="account-cell">{{ item.account }}</td>
              <td :class="['amount-cell', item.amount >= 0 ? 'is-positive' : 'is-negative']">{{ formatMoney(item.amount) }}</td>
              <td class="action-cell">
                <button v-if="item.kind !== 'bank'" type="button" @click.stop="openPotential(item)">Связать</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <footer v-if="!loading && !error" class="transactions-view__footer">
        Показано {{ filteredOperations.length }} из {{ operations.length }} операций
      </footer>
    </div>

    <div v-if="selectedOperation" class="operation-details" role="dialog" aria-modal="true" aria-labelledby="operation-details-title" @click.self="closeDetails">
      <section class="operation-details__card">
        <header class="operation-details__header">
          <div><h3 id="operation-details-title">{{ selectedOperation.title }}</h3></div>
          <button type="button" aria-label="Закрыть" @click="closeDetails">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </header>

        <div v-if="selectedOperation.kind === 'bank'" class="operation-details__body">
          <div class="operation-details__amount" :class="selectedOperation.amount > 0 && 'is-positive'">{{ formatMoney(selectedOperation.amount) }}</div>
          <dl class="operation-details__list">
            <div><dt>Дата проводки</dt><dd>{{ formatDate(selectedOperation.date) }}</dd></div>
            <div><dt>Расчётный счёт</dt><dd>{{ selectedOperation.accountNumber || selectedOperation.account }}<small v-if="selectedOperation.accountId">ID: {{ selectedOperation.accountId }}</small></dd></div>
            <div><dt>Направление</dt><dd>{{ selectedOperation.direction === 'CREDIT' ? 'Поступление' : 'Списание' }}</dd></div>
            <div><dt>Назначение</dt><dd>{{ selectedOperation.title }}</dd></div>
            <div><dt>Контрагент</dt><dd>{{ selectedOperation.counterparty }}</dd></div>
            <div><dt>Категория</dt><dd>{{ selectedOperation.category }}</dd></div>
            <div><dt>Источник</dt><dd>{{ selectedOperation.source }}</dd></div>
            <div><dt>Валюта</dt><dd>{{ selectedOperation.currency }}</dd></div>
          </dl>
          <p class="operation-details__notice">Данные банковской выписки доступны только для просмотра.</p>
        </div>

        <div v-else class="operation-details__body operation-details__form">
          <label>Название<input v-model="detailForm.title" :disabled="!selectedOperation.editable" /></label>
          <div class="operation-details__row"><label>Дата плана<input v-model="detailForm.date" type="date" :disabled="!selectedOperation.editable" /></label><label>Сумма<input v-model.number="detailForm.amount" type="number" min="1" :disabled="!selectedOperation.editable" /></label></div>
          <label>Контрагент<input v-model="detailForm.counterparty" :disabled="!selectedOperation.editable" /></label>
          <label>Категория<input v-model="detailForm.category" :disabled="!selectedOperation.editable" /></label>
          <dl class="operation-details__meta"><div><dt>Источник</dt><dd>{{ selectedOperation.source }}</dd></div><div><dt>Статус</dt><dd>{{ selectedOperation.matchStatus }}</dd></div><div><dt>Обязательность</dt><dd>{{ selectedOperation.requirement }}</dd></div><div><dt>Гибкость</dt><dd>{{ selectedOperation.flexibility }}</dd></div></dl>
        </div>

        <p v-if="detailError" class="operation-details__error">{{ detailError }}</p>
        <footer class="operation-details__footer">
          <button v-if="selectedOperation.kind !== 'bank'" type="button" class="is-secondary" @click="matchFromDetails">Связать с фактом</button>
          <button type="button" class="is-secondary" @click="closeDetails">Закрыть</button>
          <button v-if="selectedOperation.kind !== 'bank' && selectedOperation.editable" type="button" :disabled="detailSaving" @click="savePotential">{{ detailSaving ? 'Сохраняем…' : 'Сохранить изменения' }}</button>
        </footer>
      </section>
    </div>

    <div v-if="selectedPotential" class="match-modal" role="dialog" aria-modal="true" aria-labelledby="match-title" @click.self="closeMatch">
      <section class="match-modal__card">
        <header class="match-modal__header">
          <div>
            <h3 id="match-title">{{ selectedPotential.title }}</h3>
            <span>{{ formatDate(selectedPotential.date) }}, {{ formatMoney(selectedPotential.amount) }}</span>
          </div>
          <button type="button" aria-label="Закрыть" @click="closeMatch">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </header>

        <div v-if="candidatesLoading" class="match-modal__state">Ищем подходящие банковские операции…</div>
        <div v-else-if="matchCandidates.length === 0" class="match-modal__state">Подходящих операций пока нет. Потенциал останется в прогнозе.</div>
        <div v-else class="match-modal__candidates">
          <label v-for="candidate in matchCandidates" :key="candidate.transactionId" :class="['match-candidate', selectedTransactionId === candidate.transactionId && 'is-selected']">
            <input v-model="selectedTransactionId" type="radio" name="match-candidate" :value="candidate.transactionId" />
            <span class="match-candidate__main">
              <strong>{{ candidate.title }}</strong>
              <small>{{ candidate.counterpartyName || 'Без контрагента' }}, {{ formatDate(candidate.bookingDate) }}</small>
              <em>{{ candidate.reasons.join(', ') }}</em>
            </span>
            <span class="match-candidate__amount">
              <strong>{{ formatMoney(selectedPotential.amount > 0 ? candidate.amount : -candidate.amount) }}</strong>
              <small v-if="candidate.recommended">Рекомендуем</small>
              <small v-else>Совпадение {{ candidate.score }}%</small>
            </span>
          </label>
        </div>

        <p v-if="matchError" class="match-modal__error">{{ matchError }}</p>
        <footer class="match-modal__footer">
          <span>После полного совпадения потенциал исчезнет, банковская операция останется в журнале.</span>
          <div><button type="button" class="is-secondary" @click="closeMatch">Отмена</button><button type="button" :disabled="!selectedTransactionId || matching" @click="confirmMatch">{{ matching ? 'Связываем…' : 'Связать с фактом' }}</button></div>
        </footer>
      </section>
    </div>
  </section>
</template>

<style lang="scss" src="@/styles/TransactionsView.scss"></style>
