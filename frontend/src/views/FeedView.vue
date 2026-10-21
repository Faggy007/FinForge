<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  activeTab,
  showExpressModal,
  toggleFactoring,
  isOverdraftActive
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
    section: 'Сегодня, 21 октября',
    title: 'Прогнозируется кассовый дефицит 860 000 ₽ на 03 ноября',
    amount: '-860 000 ₽',
    amountColor: 'text-[#EF3124]',
    time: 'Сегодня, 09:15',
    desc: 'Списание за металлопрокат в пользу ООО «СеверСталь» (1 240 000 ₽) и единый налоговый платеж ЕНП (420 000 ₽) превышают плановые остатки на расчетном счете.',
    categories: ['action', 'credit'],
    badge: 'Решение банка: Овердрафт «Экспресс» под 14.5% (переплата ~4 783 ₽)',
    actionLabel: 'Ликвидировать разрыв за 45 сек',
    actionTarget: 'express'
  },
  {
    id: 'e2',
    section: 'Вчера, 20 октября',
    title: 'ООО «Вектор-Снаб» перенес дату оплаты по накладной № 104',
    amount: '+750 000 ₽',
    amountColor: 'text-[#0B1F35]',
    time: 'Вчера, 17:40',
    desc: 'Срок поступления 750 000 ₽ перенесен с 25 октября на 08 ноября (+14 дней отсрочки). Для получения денег сегодня доступна уступка права требования по накладной в Альфа-Факторинг.',
    categories: ['action', 'payments'],
    badge: 'Статус накладной: Верифицирована в ЭДО · 0 ₽ долговой нагрузки',
    actionLabel: 'Уступить факторингу за 2 часа',
    actionTarget: 'factoring'
  },
  {
    id: 'e3',
    section: 'Вчера, 20 октября',
    title: 'Альфа-Банк предодобрил экспресс-лимит без залога и поручительства',
    amount: 'Лимит 4.5 млн ₽',
    amountColor: 'text-[#00A86B]',
    time: 'Вчера, 11:20',
    desc: 'По результатам финансового скоринга компании повышен лимит оборотного кредитования. Средства могут быть активированы в 1 клик.',
    categories: ['credit'],
    badge: 'Доступные продукты: Овердрафт, ВКЛ, Инвестиционный кредит',
    actionLabel: 'Посмотреть условия продуктов →',
    actionTarget: 'solutions'
  },
  {
    id: 'e4',
    section: 'Ранее на этой неделе',
    title: 'Плановое списание единого налогового платежа (ЕНП)',
    amount: '-420 000 ₽',
    amountColor: 'text-[#0B1F35]',
    time: '19 октября, 14:20',
    desc: 'Плановое списание единого налогового платежа на сумму 420 000 ₽ назначено на 28 октября 2026 г. Платежное поручение синхронизировано с учетной базой 1С.',
    categories: ['payments']
  },
  {
    id: 'e5',
    section: 'Ранее на этой неделе',
    title: 'Зачисление торговой выручки по эквайрингу',
    amount: '+420 000 ₽',
    amountColor: 'text-[#00A86B]',
    time: '18 октября, 20:15',
    desc: 'Средства успешно зачислены на расчетный счет ООО «Вектор» по 14 торговым терминалам. Комиссия эквайринга составила 1.4%.',
    categories: ['payments']
  },
  {
    id: 'e6',
    section: 'Ранее на этой неделе',
    title: 'Обновлен кредитный рейтинг: 842 из 1000 («Зеленый коридор»)',
    amount: '842 балла',
    amountColor: 'text-[#00A86B]',
    time: '17 октября, 09:30',
    desc: 'Скоринговый балл подтвержден на уровне 842 из 1000 («Зеленый коридор»). Долговая нагрузка DSR составляет 18.4% при допустимом банковском нормативе до 35%.',
    categories: ['credit'],
    actionLabel: 'Смотреть скоркарту →',
    actionTarget: 'conveyor'
  }
])

const filteredFeed = computed(() => {
  if (feedFilter.value === 'all') return feedList.value
  return feedList.value.filter(item => item.categories.includes(feedFilter.value as any))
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

function handleItemAction(target?: string) {
  if (target === 'express') {
    showExpressModal.value = true
  } else if (target === 'factoring') {
    toggleFactoring()
  } else if (target === 'radar') {
    activeTab.value = 'radar'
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
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b border-[#E4E6EA]">
        <div>
          <h2 class="text-base font-black text-[#0B1F35] tracking-tight font-heading">
            Лента финансовых событий
          </h2>
          <p class="text-xs text-[#505759] mt-1">
            Хронология предиктивного мониторинга, движений по расчетному счету •4821 и статусов кредитования
          </p>
        </div>

        <div class="flex items-center gap-1.5 bg-[#F2F4F7] p-1 rounded-lg border border-[#E4E6EA] text-xs font-medium shrink-0 overflow-x-auto no-scrollbar">
          <button
            @click="feedFilter = 'all'"
            :class="['px-2.5 py-1 rounded transition-all', feedFilter === 'all' ? 'font-bold bg-white text-[#0B1F35] shadow-xs border border-[#CBD5E0]' : 'text-[#505759] hover:text-[#0B1F35]']"
          >
            Все (6)
          </button>
          <button
            @click="feedFilter = 'action'"
            :class="['px-2.5 py-1 rounded transition-all', feedFilter === 'action' ? 'font-bold bg-white text-[#0B1F35] shadow-xs border border-[#CBD5E0]' : 'text-[#505759] hover:text-[#0B1F35]']"
          >
            Требуют внимания (2)
          </button>
          <button
            @click="feedFilter = 'credit'"
            :class="['px-2.5 py-1 rounded transition-all', feedFilter === 'credit' ? 'font-bold bg-white text-[#0B1F35] shadow-xs border border-[#CBD5E0]' : 'text-[#505759] hover:text-[#0B1F35]']"
          >
            Кредиты и лимиты
          </button>
          <button
            @click="feedFilter = 'payments'"
            :class="['px-2.5 py-1 rounded transition-all', feedFilter === 'payments' ? 'font-bold bg-white text-[#0B1F35] shadow-xs border border-[#CBD5E0]' : 'text-[#505759] hover:text-[#0B1F35]']"
          >
            Платежи и выручка
          </button>
        </div>
      </div>

      <div class="mt-6 space-y-6">
        <div v-for="section in sections" :key="section.title" class="space-y-3">
          <div class="text-[11px] font-bold text-[#718096] uppercase tracking-wider px-1">
            {{ section.title }}
          </div>

          <div class="space-y-3">
            <div
              v-for="item in section.items"
              :key="item.id"
              class="p-4 rounded-xl border border-[#E4E6EA] bg-[#F8F9FA] hover:bg-white hover:border-[#CBD5E0] transition-all space-y-2.5"
            >
              <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                <div class="flex items-center gap-2">
                  <span
                    :class="[
                      'w-2 h-2 rounded-full',
                      item.categories.includes('action') ? 'bg-[#EF3124]' : 'bg-[#00A86B]'
                    ]"
                  ></span>
                  <h3 class="text-sm font-black text-[#0B1F35] font-heading">{{ item.title }}</h3>
                </div>
                <div class="flex items-center gap-2 text-xs self-start sm:self-auto font-num">
                  <span v-if="item.amount" :class="['font-bold', item.amountColor || 'text-[#0B1F35]']">
                    {{ item.amount }}
                  </span>
                  <span class="text-[#505759] text-[11px]">{{ item.time }}</span>
                </div>
              </div>

              <p class="text-xs text-[#505759] leading-relaxed pl-4">
                {{ item.desc }}
              </p>

              <div v-if="item.badge" class="pl-4">
                <span class="inline-block text-[10px] font-bold text-[#EF3124] bg-[#FFF5F5] border border-[#FED7D7] px-2 py-0.5 rounded">
                  {{ item.badge }}
                </span>
              </div>

              <div v-if="item.actionLabel" class="pl-4 pt-1 flex items-center gap-3">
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

<style lang="scss" src="@/styles/FeedView.scss"></style>
