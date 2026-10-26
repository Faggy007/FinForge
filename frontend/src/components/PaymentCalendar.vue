<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'
import { formatEventDate } from '../utils/formatters'

const {
  payments,
  calendarOperations,
  balancesData,
  companyData,
  forecastData,
  isOverdraftActive,
  isPaymentSplit,
  isFactored,
  currentDeficitSum,
  showExpressModal,
  showEventDialog,
  toggleSplit,
  toggleFactoring,
  openAdjustModal,
  exportCalendarExcel,
  formatMoney,
  formatSignedMoney
} = useCabinetState()

const exporting = ref(false)

async function onExportExcel() {
  if (exporting.value) return
  exporting.value = true
  try {
    await exportCalendarExcel()
  } finally {
    exporting.value = false
  }
}

function statusClass(item: { paymentStatus?: string; kind?: string }) {
  const code = item.paymentStatus || (item.kind === 'bank' ? 'EXECUTED' : '')
  if (code === 'OVERDUE') return 'status-tag status-tag--overdue'
  if (code === 'EXECUTED') return 'status-tag status-tag--done'
  if (code === 'DUE_TODAY') return 'status-tag status-tag--due'
  if (code === 'PARTIAL') return 'status-tag status-tag--partial'
  return 'status-tag status-tag--planned'
}

const mode = ref<'list' | 'grid'>('list')

const calendarStats = computed(() => {
  const items = calendarOperations.value
  const total = items.reduce((sum, p) => sum + Math.abs(p.amount), 0)
  return { count: items.length, total }
})

const calendarRows = computed(() => {
  return [...calendarOperations.value].sort((a, b) => (a.rawDate || '').localeCompare(b.rawDate || ''))
})

const accountMask = computed(() => {
  const acc = balancesData.value.accounts?.[0]?.maskedNumber || companyData.value.accountNumber || '•4821'
  return acc.replace('•••• ', '•')
})

const markedDays = computed<Record<number, 'income' | 'expense'>>(() => {
  const map: Record<number, 'income' | 'expense'> = {}
  for (const row of calendarRows.value) {
    if (row.rawDate) {
      const day = parseInt(row.rawDate.split('-')[2], 10)
      if (!isNaN(day)) {
        map[day] = row.type === 'income' ? 'income' : 'expense'
      }
    }
  }
  return Object.keys(map).length > 0 ? map : {
    4: 'expense',
    7: 'expense',
    11: 'income',
    17: 'expense',
    25: 'income',
    28: 'expense'
  }
})

const calendarDays = computed(() => {
  const firstRow = calendarRows.value[0]
  const raw = firstRow?.rawDate || forecastData.value.cashGapDate || '2026-10-01'
  const parts = raw.split('-')
  const year = parseInt(parts[0], 10) || 2026
  const month = (parseInt(parts[1], 10) || 10) - 1
  const firstDay = new Date(year, month, 1)
  const leadCount = (firstDay.getDay() + 6) % 7
  const prevMonthLastDay = new Date(year, month, 0).getDate()
  const daysInMonth = new Date(year, month + 1, 0).getDate()

  const cells = []
  for (let i = leadCount - 1; i >= 0; i--) {
    cells.push({
      num: prevMonthLastDay - i,
      muted: true,
      type: null,
      note: ''
    })
  }
  for (let day = 1; day <= daysInMonth; day++) {
    const type = markedDays.value[day] || null
    const note = type === 'income' ? '+ приход' : type === 'expense' ? '− расход' : ''
    cells.push({
      num: day,
      muted: false,
      type,
      note
    })
  }
  return cells
})
</script>

<template>
  <div class="payment-calendar" id="calendar">
    <div class="payment-calendar__header">
      <div class="title-group">
        <h3 class="title font-heading">
          Реестр и календарь платежей
        </h3>
        <div class="subtitle">Период: Октябрь — Ноябрь 2026. Синхронизировано с 1С и выпиской р/с {{ accountMask }}</div>
      </div>
      <div class="controls">
        <div class="mode-toggle">
          <button
            @click="mode = 'list'"
            :class="[mode === 'list' ? 'active' : '']"
          >
            Таблица
          </button>
          <button
            @click="mode = 'grid'"
            :class="[mode === 'grid' ? 'active' : '']"
          >
            Сетка дней
          </button>
        </div>
        <button
          @click="showEventDialog = true"
          class="btn-add-payment"
        >
          + Добавить платеж
        </button>
      </div>
    </div>

    <div v-if="mode === 'list'" class="payment-calendar__table-wrap">
      <table class="payment-table">
        <thead>
          <tr>
            <th class="w-24">Дата</th>
            <th>Контрагент и назначение</th>
            <th class="hidden sm:table-cell">Основание</th>
            <th class="hidden md:table-cell w-36">Статус</th>
            <th class="text-right">Сумма</th>
            <th class="text-right w-48">Действие</th>
          </tr>
        </thead>
        <tbody>
          <template v-for="item in calendarRows" :key="item.id">
            <tr v-if="!item.isDeficitPeak" class="payment-table__row">
              <td class="font-num text-xs font-semibold text-alfa-dark-text whitespace-nowrap">
                {{ item.date }}
              </td>
              <td>
                <div class="font-medium text-xs text-alfa-dark-text">{{ item.name }}</div>
                <div class="text-[11px] text-alfa-slate mt-0.5 sm:hidden">{{ item.subtitle }}</div>
              </td>
              <td class="hidden sm:table-cell text-xs text-alfa-slate">
                <div class="flex items-center gap-1.5">
                  <span :class="['source-tag', item.kind === 'bank' ? 'source-tag--fact' : 'source-tag--potential']">
                    {{ item.kind === 'bank' ? 'Факт' : 'План' }}
                  </span>
                  <span class="text-xs text-alfa-slate">{{ item.subtitle }}</span>
                </div>
              </td>
              <td class="hidden md:table-cell">
                <span :class="statusClass(item)">
                  {{ item.paymentStatusLabel || (item.kind === 'bank' ? 'Исполнен' : 'Запланирован') }}
                </span>
              </td>
              <td class="text-right whitespace-nowrap">
                <span :class="['font-num font-semibold text-xs', item.type === 'income' ? 'text-[#01A53D]' : 'text-alfa-dark-text']">
                  {{ item.amount > 0 ? '+' : '' }}{{ formatMoney(item.amount) }}
                </span>
              </td>
              <td class="text-right whitespace-nowrap">
                <div class="flex items-center justify-end gap-1.5">
                  <button
                    v-if="item.canSplit"
                    @click="toggleSplit"
                    :class="['btn-row-action', isPaymentSplit && 'btn-row-action--active']"
                  >
                    {{ isPaymentSplit ? 'Отменить перенос' : 'Перенести на 15.11' }}
                  </button>
                  <button
                    v-if="item.canFactor"
                    @click="toggleFactoring"
                    :class="['btn-row-action', isFactored && 'btn-row-action--active']"
                  >
                    {{ isFactored ? 'В факторинге' : 'В факторинг' }}
                  </button>
                  <button
                    v-if="item.kind === 'bank'"
                    class="btn-row-action btn-row-action--readonly"
                    disabled
                  >
                    Из выписки
                  </button>
                  <button
                    v-else-if="!item.canSplit && !item.canFactor"
                    @click="openAdjustModal(item.id)"
                    class="btn-row-action text-alfa-slate"
                  >
                    Изменить
                  </button>
                </div>
              </td>
            </tr>

            <tr
              v-else
              :class="['payment-table__peak-row', isOverdraftActive ? 'peak-resolved' : 'peak-danger']"
            >
              <td class="font-num text-xs font-bold whitespace-nowrap">
                {{ item.date || formatEventDate(forecastData.cashGapDate) || '05 ноя' }}
              </td>
              <td>
                <div>
                  <span class="font-semibold text-xs">
                    {{ item.name || (isOverdraftActive ? 'Кассовый разрыв ликвидирован овердрафтом' : 'Прогнозируемый кассовый дефицит (пик выплат)') }}
                  </span>
                </div>
                <div class="text-[11px] text-alfa-slate mt-0.5">
                  {{ item.subtitle || (isOverdraftActive ? 'Платежи защищены от срыва' : 'Обязательные расходы превышают остаток') }}
                </div>
              </td>
              <td class="hidden sm:table-cell text-xs text-alfa-slate">
                <span class="source-tag">{{ item.source || 'Прогноз' }}</span>
              </td>
              <td class="hidden md:table-cell">
                <span class="status-tag status-tag--planned">Прогноз</span>
              </td>
              <td class="text-right whitespace-nowrap">
                <span :class="['font-num font-bold text-xs', isOverdraftActive ? 'text-[#01A53D]' : 'text-alfa-red']">
                  {{ isOverdraftActive ? formatSignedMoney(forecastData.minimumBalance >= 0 ? forecastData.minimumBalance : 420000) : formatMoney(item.amount || currentDeficitSum) }}
                </span>
              </td>
              <td class="text-right whitespace-nowrap">
                <button
                  v-if="!isOverdraftActive"
                  @click="showExpressModal = true"
                  class="btn-alfa-primary text-xs py-1 px-2.5"
                >
                  Запросить овердрафт
                </button>
                <span v-else class="text-xs font-medium text-[#01A53D]">
                  Овердрафт подключен
                </span>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <div v-else class="mt-4">
      <div class="weekdays">
        <span>Пн</span><span>Вт</span><span>Ср</span><span>Чт</span><span>Пт</span><span>Сб</span><span>Вс</span>
      </div>
      <div class="days">
        <div
          v-for="(cell, idx) in calendarDays"
          :key="idx"
          :class="['day', cell.muted && 'muted', cell.type && `has-${cell.type}`]"
        >
          <b>{{ cell.num }}</b>
          <small v-if="cell.note">{{ cell.note }}</small>
        </div>
      </div>
    </div>

    <div class="payment-calendar__footer">
      <div class="text-xs text-alfa-slate">
        Последние операции (факт + потенциал): <strong>{{ calendarStats.count }}</strong> на сумму
        <strong>{{ formatMoney(calendarStats.total) }}</strong>
      </div>
      <button @click="onExportExcel" class="btn-export" :disabled="exporting">
        {{ exporting ? 'Формируем Excel…' : 'Выгрузить реестр в Excel →' }}
      </button>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/PaymentCalendar.scss"></style>
