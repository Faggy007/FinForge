<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeTab,
  showExpressModal,
  toggleFactoring,
  feedItems,
  companyData,
  primaryAccountMasked,
  refreshDashboard,
} = useCabinetState()

const feedFilter = ref<'all' | 'action' | 'credit' | 'payments'>('all')
const loading = ref(false)

interface FeedItem {
  id: string
  section: string
  title: string
  amount?: string
  amountColor?: string
  time: string
  desc: string
  categories: Array<'action' | 'credit' | 'payments'>
  badge?: string
  actionLabel?: string
  actionTarget?: 'radar' | 'solutions' | 'conveyor' | 'express' | 'factoring'
}

function categorize(title: string, type?: string): Array<'action' | 'credit' | 'payments'> {
  const t = `${title} ${type || ''}`.toLowerCase()
  const cats: Array<'action' | 'credit' | 'payments'> = []
  if (
    t.includes('кредит') ||
    t.includes('овердрафт') ||
    t.includes('заявк') ||
    t.includes('лимит') ||
    t.includes('банк') ||
    t.includes('loan')
  ) {
    cats.push('credit')
  }
  if (
    t.includes('дефицит') ||
    t.includes('разрыв') ||
    t.includes('вниман') ||
    t.includes('отказ') ||
    t.includes('дополнител') ||
    t.includes('requires')
  ) {
    cats.push('action')
  }
  if (
    t.includes('платёж') ||
    t.includes('платеж') ||
    t.includes('календар') ||
    t.includes('свер') ||
    t.includes('выписк') ||
    t.includes('поступ') ||
    t.includes('cash') ||
    t.includes('forecast')
  ) {
    cats.push('payments')
  }
  if (!cats.length) cats.push('payments')
  return cats
}

function mapFeedRow(f: {
  id: string
  title: string
  desc?: string
  amount?: string
  dateText?: string
  timeText?: string
  type?: string
  requiresAction?: boolean
}): FeedItem {
  const titleLower = (f.title || '').toLowerCase()
  const typeLower = String(f.type || '').toLowerCase()
  const cats = categorize(f.title || '', f.type)
  const isDeficit = titleLower.includes('дефицит') || titleLower.includes('разрыв')
  const isCredit = cats.includes('credit')
  const isMatch = typeLower.includes('matched') || titleLower.includes('сверен')
  let target: FeedItem['actionTarget']
  if (isCredit && (titleLower.includes('одобр') || titleLower.includes('лимит') || titleLower.includes('выдан'))) {
    target = 'conveyor'
  } else if (isDeficit || titleLower.includes('овердрафт')) {
    target = 'express'
  } else if (titleLower.includes('факторинг')) {
    target = 'factoring'
  } else if (isCredit) {
    target = 'solutions'
  } else if (isMatch) {
    target = 'radar'
  }
  return {
    id: f.id,
    section: f.dateText || 'События',
    title: f.title,
    amount: f.amount,
    amountColor: isDeficit || titleLower.includes('отказ') ? 'text-[#EF3124]' : 'text-[#121213]',
    time: f.timeText
      ? f.dateText
        ? `${f.dateText}, ${f.timeText}`
        : f.timeText
      : f.dateText || 'Сегодня',
    desc: f.desc || '',
    categories: f.requiresAction && !cats.includes('action') ? [...cats, 'action'] : cats,
    actionLabel: target ? 'Перейти' : undefined,
    actionTarget: target,
  }
}

const displayFeed = computed<FeedItem[]>(() => {
  return (feedItems.value || []).map((f: any) =>
    mapFeedRow({
      id: f.id,
      title: f.title,
      desc: f.desc,
      amount: f.amount,
      dateText: f.dateText,
      timeText: f.timeText,
      type: f.type,
      requiresAction: Boolean(f.requiresAction),
    })
  )
})

const allCount = computed(() => displayFeed.value.length)
const actionCount = computed(() => displayFeed.value.filter((item) => item.categories.includes('action')).length)
const accountLabel = computed(() => primaryAccountMasked.value)

const filteredFeed = computed(() => {
  if (feedFilter.value === 'all') return displayFeed.value
  return displayFeed.value.filter((item) => item.categories.includes(feedFilter.value as any))
})

const sections = computed(() => {
  const result: { title: string; items: FeedItem[] }[] = []
  filteredFeed.value.forEach((item) => {
    let group = result.find((g) => g.title === item.section)
    if (!group) {
      group = { title: item.section, items: [] }
      result.push(group)
    }
    group.items.push(item)
  })
  return result
})

function handleItemAction(target?: FeedItem['actionTarget']) {
  if (!target) return
  if (target === 'express') {
    showExpressModal.value = true
  } else if (target === 'factoring') {
    toggleFactoring()
  } else if (target === 'solutions') {
    activeTab.value = 'solutions'
  } else if (target === 'conveyor') {
    activeTab.value = 'conveyor'
  } else if (target === 'radar') {
    activeTab.value = 'radar'
  }
}

onMounted(async () => {
  loading.value = true
  try {
    await refreshDashboard()
  } catch {
    /* лента останется из последнего дашборда */
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-5">
    <div class="alfa-card p-6">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b border-[#E7E8EB]">
        <div>
          <h2 class="text-base font-medium text-[#121213] tracking-tight font-heading">
            Лента финансовых событий
          </h2>
          <p class="text-xs text-[#5F5F66] mt-1">
            Живая хронология из базы: платежи, сверка плана с фактом, статусы заявок по счёту {{ accountLabel }}
          </p>
        </div>

        <div class="flex items-center gap-1.5 bg-[#EDEEF0] p-1 rounded-lg border border-[#E7E8EB] text-xs font-medium shrink-0 overflow-x-auto no-scrollbar">
          <button
            @click="feedFilter = 'all'"
            :class="['px-2.5 py-1 rounded-md transition-all', feedFilter === 'all' ? 'font-medium bg-white text-[#121213] shadow-xs' : 'text-[#5F5F66] hover:text-[#121213]']"
          >
            Все ({{ allCount }})
          </button>
          <button
            @click="feedFilter = 'action'"
            :class="['px-2.5 py-1 rounded-md transition-all', feedFilter === 'action' ? 'font-medium bg-white text-[#121213] shadow-xs' : 'text-[#5F5F66] hover:text-[#121213]']"
          >
            Требуют внимания ({{ actionCount }})
          </button>
          <button
            @click="feedFilter = 'credit'"
            :class="['px-2.5 py-1 rounded-md transition-all', feedFilter === 'credit' ? 'font-medium bg-white text-[#121213] shadow-xs' : 'text-[#5F5F66] hover:text-[#121213]']"
          >
            Кредиты и лимиты
          </button>
          <button
            @click="feedFilter = 'payments'"
            :class="['px-2.5 py-1 rounded-md transition-all', feedFilter === 'payments' ? 'font-medium bg-white text-[#121213] shadow-xs' : 'text-[#5F5F66] hover:text-[#121213]']"
          >
            Платежи и выручка
          </button>
        </div>
      </div>

      <div v-if="loading" class="mt-8 text-sm text-[#5F5F66]">Загружаем ленту…</div>

      <div v-else-if="!displayFeed.length" class="mt-8 rounded-xl border border-dashed border-[#D2D3D9] bg-[#F7F8FA] p-6 text-center">
        <p class="text-sm font-medium text-[#121213]">Пока нет событий</p>
        <p class="text-xs text-[#5F5F66] mt-2 leading-relaxed">
          Лента заполняется из базы: добавление платежей, сверка плана с выпиской, отправка заявки, решение банка и выдача лимита.
        </p>
      </div>

      <div v-else class="mt-6 space-y-6">
        <div v-for="section in sections" :key="section.title" class="space-y-3">
          <div class="text-[11px] font-semibold text-[#898991] uppercase tracking-wider px-1">
            {{ section.title }}
          </div>

          <div class="space-y-3">
            <div
              v-for="item in section.items"
              :key="item.id"
              class="p-4 rounded-xl border border-[#E7E8EB] bg-[#F2F3F5] hover:bg-white hover:border-[#D2D3D9] transition-all space-y-2.5"
            >
              <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                <div>
                  <h3 class="text-sm font-medium text-[#121213] font-heading">{{ item.title }}</h3>
                </div>
                <div class="flex items-center gap-2 text-xs self-start sm:self-auto font-num">
                  <span v-if="item.amount" :class="['font-semibold', item.amountColor || 'text-[#121213]']">
                    {{ item.amount }}
                  </span>
                  <span class="text-[#898991] text-[11px]">{{ item.time }}</span>
                </div>
              </div>

              <p class="text-xs text-[#5F5F66] leading-relaxed">
                {{ item.desc }}
              </p>

              <div v-if="item.badge" class="text-xs font-medium text-[#EF3124]">
                {{ item.badge }}
              </div>

              <div v-if="item.actionLabel" class="pt-1 flex items-center gap-3">
                <button
                  @click="handleItemAction(item.actionTarget)"
                  class="btn-alfa-primary text-xs py-1.5 px-3"
                >
                  {{ item.actionLabel }}
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
