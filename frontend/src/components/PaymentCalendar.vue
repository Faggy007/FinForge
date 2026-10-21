<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  payments,
  isOverdraftActive,
  isPaymentSplit,
  isFactored,
  currentDeficitSum,
  showExpressModal,
  showEventDialog,
  toggleSplit,
  toggleFactoring,
  toast
} = useCabinetState()

const mode = ref<'list' | 'grid'>('list')

function exportToExcel() {
  toast('Платёжный календарь выгружен в формате Excel (1С)')
}

const markedDays: Record<number, 'income' | 'expense'> = {
  4: 'expense',
  7: 'expense',
  11: 'income',
  17: 'expense',
  25: 'income',
  28: 'expense'
}

const calendarDays = computed(() => {
  const cells = []
  for (let i = 0; i < 3; i++) {
    cells.push({
      num: 29 + i,
      muted: true,
      type: null,
      note: ''
    })
  }
  for (let day = 1; day <= 30; day++) {
    const type = markedDays[day] || null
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
  <div class="alfa-card p-5" id="calendar">
    <div class="flex items-center justify-between pb-3 border-b border-[#E4E6EA]">
      <div>
        <h3 class="text-xs font-black text-[#0B1F35] uppercase tracking-wide font-heading">
          Платёжный календарь
        </h3>
        <div class="text-[10px] text-[#505759]">Октябрь — ноябрь · Синхронизация с 1С</div>
      </div>
      <div class="flex items-center gap-2">
        <div class="flex items-center bg-[#F2F4F7] p-0.5 rounded text-xs border border-[#E4E6EA]">
          <button
            @click="mode = 'list'"
            :class="['px-2.5 py-1 rounded transition-colors', mode === 'list' ? 'font-bold bg-white text-[#0B1F35] shadow-xs' : 'font-medium text-[#505759] hover:text-[#0B1F35]']"
          >
            Список
          </button>
          <button
            @click="mode = 'grid'"
            :class="['px-2.5 py-1 rounded transition-colors', mode === 'grid' ? 'font-bold bg-white text-[#0B1F35] shadow-xs' : 'font-medium text-[#505759] hover:text-[#0B1F35]']"
          >
            Календарь
          </button>
        </div>
        <button
          @click="showEventDialog = true"
          class="w-7 h-7 rounded bg-[#EF3124] text-white flex items-center justify-center font-bold text-base shadow-xs hover:bg-[#D92015] transition-colors"
          title="Добавить событие"
        >
          +
        </button>
      </div>
    </div>

    <div v-if="mode === 'list'" class="divide-y divide-[#E4E6EA] mt-2 text-xs">
      <template v-for="item in payments" :key="item.id">
        <div v-if="!item.isDeficitPeak" class="py-2.5 space-y-1.5">
          <div class="flex items-start justify-between">
            <div>
              <div class="font-bold text-[#0B1F35]">
                <span class="text-xs font-semibold text-[#505759] mr-1.5">{{ item.date }}</span>
                {{ item.name }}
              </div>
              <div :class="['text-[11px]', item.canFactor ? 'text-amber-700 font-semibold' : 'text-[#505759]']">
                {{ item.subtitle }}
              </div>
            </div>
            <span :class="['font-num font-bold', item.type === 'income' ? 'text-[#00A86B]' : 'text-[#EF3124]']">
              {{ item.amount > 0 ? '+' : '' }}{{ item.amount.toLocaleString('ru-RU') }} ₽
            </span>
          </div>

          <div v-if="item.canSplit" class="flex gap-1.5 text-[10px]">
            <button
              @click="toggleSplit"
              :class="['px-2 py-0.5 rounded font-bold border transition-colors', isPaymentSplit ? 'bg-[#0B1F35] text-white border-[#0B1F35]' : 'bg-[#F2F4F7] hover:bg-[#E4E6EA] text-[#0B1F35] border-[#CBD5E0]']"
            >
              {{ isPaymentSplit ? 'Отменить разбивку' : 'Разбить 50% на 15.11' }}
            </button>
            <button
              v-if="!isOverdraftActive"
              @click="showExpressModal = true"
              class="px-2 py-0.5 rounded bg-[#FEECEC] hover:bg-[#FCDAD7] text-[#EF3124] font-bold transition-colors"
            >
              Покрыть овердрафтом
            </button>
          </div>

          <div v-if="item.canFactor" class="flex gap-1.5 text-[10px]">
            <button
              @click="toggleFactoring"
              :class="['px-2 py-0.5 rounded font-bold border transition-colors', isFactored ? 'bg-[#00A86B] text-white border-[#00A86B]' : 'bg-[#EAF7EE] hover:bg-[#D4EFE3] text-[#00A86B] border-[#B2E5D0]']"
            >
              {{ isFactored ? 'Отменить факторинг' : 'Уступить факторингу (деньги сегодня)' }}
            </button>
          </div>
        </div>

        <div
          v-else
          :class="[
            'py-2.5 flex items-start justify-between -mx-2 px-2 rounded-lg',
            isOverdraftActive ? 'bg-[#EAF7EE]' : 'bg-[#FFF5F5]'
          ]"
        >
          <div>
            <div :class="['font-bold', isOverdraftActive ? 'text-[#00A86B]' : 'text-[#EF3124]']">
              <span class="text-xs font-semibold mr-1.5">03 ноя</span>
              {{ isOverdraftActive ? 'Кассовый разрыв ликвидирован' : 'Пик кассового разрыва' }}
            </div>
            <div :class="['text-[11px]', isOverdraftActive ? 'text-[#00A86B]' : 'text-[#EF3124]']">
              {{ isOverdraftActive ? 'Овердрафт активен, счета исполняются' : 'Кассовый разрыв без кредита' }}
            </div>
          </div>
          <span :class="['font-num font-black', isOverdraftActive ? 'text-[#00A86B]' : 'text-[#EF3124]']">
            {{ isOverdraftActive ? '+420 000 ₽' : currentDeficitSum.toLocaleString('ru-RU') + ' ₽' }}
          </span>
        </div>
      </template>
    </div>

    <div v-else class="mt-3">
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

    <div class="mt-4 pt-3 border-t border-[#E4E6EA] flex justify-between items-center text-xs">
      <button @click="showEventDialog = true" class="btn-alfa-secondary text-xs py-1.5 px-3">
        + Добавить событие в календарь
      </button>
      <button @click="exportToExcel" class="text-xs text-[#505759] hover:text-[#0B1F35] font-bold">
        Выгрузить в 1С / Excel →
      </button>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/PaymentCalendar.scss"></style>
