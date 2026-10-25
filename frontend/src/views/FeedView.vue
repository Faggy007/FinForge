<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeTab,
  showExpressModal,
  toggleFactoring,
  isOverdraftActive,
  feedItems,
  companyData
} = useCabinetState()

const feedFilter = ref<'all' | 'action' | 'credit' | 'payments'>('all')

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

const feedList = ref<FeedItem[]>([
  {
    id: 'e1',
    section: 'Сегодня',
    title: 'Прогнозируется кассовый дефицит 860 000 ₽ на 03 ноября',
    amount: '-860 000 ₽',
    amountColor: 'text-[#EF3124]',
    time: 'Сегодня, 09:15',
    desc: 'Списание за металлопрокат в пользу ООО «СеверСталь» (1 240 000 ₽) и единый налоговый платеж ЕНП (420 000 ₽) превышают плановые остатки на расчетном счете.',
    categories: ['action', 'credit'],
    badge: 'Решение банка: Овердрафт «Экспресс» под 14.5% (переплата ~4 783 ₽)',
    actionLabel: 'Узнать подробнее',
    actionTarget: 'express'
  },
  {
    id: 'e2',
    section: 'Вчера',
    title: 'ООО «Вектор-Снаб» перенес дату оплаты по накладной № 104',
    amount: '+750 000 ₽',
    amountColor: 'text-[#121213]',
    time: 'Вчера, 17:40',
    desc: 'Срок поступления 750 000 ₽ перенесен с 25 октября на 08 ноября (+14 дней отсрочки). Для получения денег сегодня доступна уступка права требования по накладной в Альфа-Факторинг.',
    categories: ['action', 'payments'],
    badge: 'Статус накладной: Верифицирована в ЭДО (0 ₽ долговой нагрузки)',
    actionLabel: 'Узнать подробнее',
    actionTarget: 'factoring'
  },
  {
    id: 'e3',
    section: 'Вчера',
    title: 'Альфа-Банк предодобрил экспресс-лимит без залога и поручительства',
    amount: 'Лимит 4.5 млн ₽',
    amountColor: 'text-[#17D055]',
    time: 'Вчера, 11:20',
    desc: 'По результатам финансового скоринга компании повышен лимит оборотного кредитования. Средства могут быть активированы в 1 клик.',
    categories: ['credit'],
    badge: 'Доступные продукты: Овердрафт, ВКЛ, Инвестиционный кредит',
    actionLabel: 'Узнать подробнее',
    actionTarget: 'solutions'
  },
  {
    id: 'e4',
    section: 'Ранее на этой неделе',
    title: 'Плановое списание единого налогового платежа (ЕНП)',
    amount: '-420 000 ₽',
    amountColor: 'text-[#121213]',
    time: '19 октября, 14:20',
    desc: 'Плановое списание единого налогового платежа на сумму 420 000 ₽ назначено на 28 октября 2026 г. Платежное поручение синхронизировано с учетной базой 1С.',
    categories: ['payments']
  },
  {
    id: 'e5',
    section: 'Ранее на этой неделе',
    title: 'Зачисление торговой выручки по эквайрингу',
    amount: '+420 000 ₽',
    amountColor: 'text-[#17D055]',
    time: '18 октября, 20:15',
    desc: 'Средства успешно зачислены на расчетный счет ООО «Вектор» по 14 торговым терминалам. Комиссия эквайринга составила 1.4%.',
    categories: ['payments']
  },
  {
    id: 'e6',
    section: 'Ранее на этой неделе',
    title: 'Обновлен кредитный рейтинг: 842 из 1000 («Зеленый коридор»)',
    amount: '842 балла',
    amountColor: 'text-[#17D055]',
    time: '17 октября, 09:30',
    desc: 'Скоринговый балл подтвержден на уровне 842 из 1000 («Зеленый коридор»). Долговая нагрузка DSR составляет 18.4% при допустимом банковском нормативе до 35%.',
    categories: ['credit'],
    actionLabel: 'Узнать подробнее',
    actionTarget: 'conveyor'
  }
])

const displayFeed = computed<FeedItem[]>(() => {
  if (feedItems.value && feedItems.value.length > 0) {
    return feedItems.value.map((f) => {
      const titleLower = (f.title || '').toLowerCase()
      const isDeficit = titleLower.includes('дефицит') || titleLower.includes('разрыв')
      const isCredit = titleLower.includes('овердрафт') || titleLower.includes('кредит')
      const isFactoring = titleLower.includes('факторинг') || titleLower.includes('накладная')
      const target: FeedItem['actionTarget'] = isCredit ? 'solutions' : isDeficit ? 'express' : isFactoring ? 'factoring' : undefined
      const cats: Array<'action' | 'credit' | 'payments'> = isCredit ? ['action', 'credit'] : isDeficit ? ['action', 'payments'] : ['payments']
      return {
        id: f.id,
        section: f.dateText || 'События',
        title: f.title,
        amount: f.amount,
        amountColor: isDeficit ? 'text-[#EF3124]' : 'text-[#121213]',
        time: f.timeText ? (f.dateText ? f.dateText + ', ' + f.timeText : f.timeText) : f.dateText || 'Сегодня',
        desc: f.desc,
        categories: cats,
        actionLabel: target ? 'Узнать подробнее' : undefined,
        actionTarget: target,
      }
    })
  }
  return feedList.value
})

const allCount = computed(() => displayFeed.value.length)
const actionCount = computed(() => displayFeed.value.filter(item => item.categories.includes('action')).length)
const accountLabel = computed(() => companyData.value.accountNumber || '•4821')

const filteredFeed = computed(() => {
  if (feedFilter.value === 'all') return displayFeed.value
  return displayFeed.value.filter(item => item.categories.includes(feedFilter.value as any))
})

const sections = computed(() => {
  const result: { title: string; items: FeedItem[] }[] = []
  filteredFeed.value.forEach(item => {
    let group = result.find(g => g.title === item.section)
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
  }
}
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
            Хронология предиктивного мониторинга, движений по расчетному счету {{ accountLabel }} и статусов кредитования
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

      <div class="mt-6 space-y-6">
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
