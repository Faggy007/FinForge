<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'
import InfoTooltip from '../components/InfoTooltip.vue'

const {
  isOverdraftActive,
  overdraftAmount,
  activeApplication,
  companyData,
  primaryAccountMasked,
  restartExpressConveyor,
  signCurrentApplication,
  toast
} = useCabinetState()

const confirmCode = ref('1234')
const signing = ref(false)
const restarting = ref(false)

// Статус берём только из заявки; isOverdraftActive не подменяет отказ на «выдано»
const status = computed(() => String(activeApplication.value?.status || ''))
const limitIssued = computed(
  () => status.value === 'ISSUED' || (isOverdraftActive.value && !status.value)
)

const scoring = computed(() => activeApplication.value?.scoring || activeApplication.value?.decision?.scoring || null)
const score = computed(() => Number(scoring.value?.score || activeApplication.value?.score || 842))
const riskClass = computed(() => scoring.value?.riskClass || 'A')
const factors = computed(() => {
  const list = scoring.value?.factors
  if (list?.length) return list
  return [
    { name: 'Платёжная дисциплина по счетам Альфа-Банка', score: 950, maxScore: 1000, comment: 'высокая' },
    { name: 'Стабильность выручки', score: 880, maxScore: 1000, comment: 'стабильно' },
    { name: 'Долговая нагрузка с учётом новой заявки', score: 740, maxScore: 1000, comment: 'умеренно' },
    { name: 'Проверка учредителей и директора', score: 920, maxScore: 1000, comment: 'чисто' }
  ]
})

const decision = computed(() => activeApplication.value?.decision || null)
const decisionReasons = computed(() => decision.value?.reasons || [])
const offer = computed(() => activeApplication.value?.offer || decision.value?.offer || null)
const approvedAmount = computed(() =>
  Number(offer.value?.approvedAmount || overdraftAmount.value)
)
const requestedAmount = computed(() =>
  Number(activeApplication.value?.requestedAmount || overdraftAmount.value)
)
const changeReason = computed(() => offer.value?.changeReason || '')

const isRejected = computed(() => status.value === 'REJECTED')
const isChanged = computed(() => status.value === 'APPROVED_WITH_CHANGES')
const canSign = computed(() =>
  ['APPROVED', 'APPROVED_WITH_CHANGES'].includes(status.value) && !limitIssued.value
)

const decisionTitle = computed(() => {
  if (limitIssued.value || status.value === 'ISSUED') return 'Лимит выдан'
  if (isRejected.value) return 'Отказ'
  if (isChanged.value) return 'Одобрено с изменениями'
  if (status.value === 'APPROVED') return 'Одобрено'
  if (status.value === 'MANUAL_REVIEW') return 'На ручном рассмотрении'
  if (status.value === 'NEED_MORE_DATA') return 'Нужны данные'
  if (!status.value) return 'Нет активной заявки'
  return 'Ожидает решения'
})

const stepDone = computed(() => {
  const s = status.value
  const decided = ['APPROVED', 'APPROVED_WITH_CHANGES', 'REJECTED', 'ISSUED', 'NEED_MORE_DATA', 'MANUAL_REVIEW'].includes(s)
  return {
    draft: Boolean(activeApplication.value) || limitIssued.value,
    checks: decided || ['SUBMITTED', 'CHECKS_IN_PROGRESS', 'IN_REVIEW'].includes(s),
    scoring: decided,
    approved: ['APPROVED', 'APPROVED_WITH_CHANGES', 'ISSUED'].includes(s),
    rejected: s === 'REJECTED',
    signed: s === 'ISSUED',
    issued: s === 'ISSUED' || limitIssued.value,
  }
})

type StepState = 'done' | 'current' | 'rejected' | 'pending'

interface PipelineStep {
  title: string
  desc: string
  state: StepState
}

const pipelineSteps = computed<PipelineStep[]>(() => [
  {
    title: 'Черновик',
    desc: 'Сформирован',
    state: 'done'
  },
  {
    title: 'Проверки',
    desc: 'ФНС / БКИ',
    state: stepDone.value.checks ? 'done' : 'current'
  },
  {
    title: 'Скоринг',
    desc: `${score.value} / 1000`,
    state: stepDone.value.scoring ? 'done' : stepDone.value.checks ? 'current' : 'pending'
  },
  {
    title: 'Решение',
    desc: decisionTitle.value,
    state: stepDone.value.rejected
      ? 'rejected'
      : stepDone.value.approved
        ? 'done'
        : stepDone.value.scoring
          ? 'current'
          : 'pending'
  },
  {
    title: 'Подписание',
    desc: stepDone.value.signed ? 'Подписано' : canSign.value ? 'Ожидает подписи' : '—',
    state: stepDone.value.signed ? 'done' : canSign.value ? 'current' : 'pending'
  },
  {
    title: 'Выдача',
    desc: stepDone.value.issued ? 'Лимит открыт' : 'После подписания',
    state: stepDone.value.issued ? 'done' : 'pending'
  }
])

function isPrevLineActive(idx: number): boolean {
  if (idx <= 0) return false
  return pipelineSteps.value[idx - 1].state === 'done'
}

function isNextLineActive(idx: number): boolean {
  if (idx >= pipelineSteps.value.length - 1) return false
  return pipelineSteps.value[idx].state === 'done'
}

function factorWidth(f: { score: number; maxScore?: number }) {
  const max = f.maxScore || 1000
  return Math.round((f.score / max) * 100) + '%'
}

function factorTone(score: number) {
  if (score >= 850) return 'text-[#17D055]'
  if (score >= 650) return 'text-[#FA9313]'
  return 'text-[#EF3124]'
}

async function handleSign() {
  if (confirmCode.value.length < 4) {
    toast('Введите код подтверждения')
    return
  }
  if (isRejected.value) {
    toast('Подписание недоступно при отказе')
    return
  }
  signing.value = true
  try {
    await signCurrentApplication()
    toast('Лимит овердрафта успешно подключен!')
  } catch (err) {
    toast(err instanceof Error ? err.message : 'Ошибка подписания')
  } finally {
    signing.value = false
  }
}

async function retriggerSimulation() {
  restarting.value = true
  try {
    const result: any = await restartExpressConveyor()
    const nextStatus = String(result?.status || activeApplication.value?.status || '')
    if (nextStatus === 'REJECTED') {
      toast('Конвейер сброшен: банк отказал по текущей сумме. Уменьшите сумму и перезапустите')
    } else if (['APPROVED', 'APPROVED_WITH_CHANGES'].includes(nextStatus)) {
      toast('Конвейер сброшен: заявка одобрена, можно подписать')
    } else if (nextStatus === 'ISSUED') {
      toast('Конвейер сброшен: лимит снова выдан')
    } else {
      toast('Симуляция кредитного конвейера обновлена')
    }
  } catch (err) {
    toast(err instanceof Error ? err.message : 'Не удалось перезапустить симуляцию')
  } finally {
    restarting.value = false
  }
}
</script>

<template>
  <div class="conveyor-view">
    <div class="conveyor-view__card">
      <div class="conveyor-card-header">
        <div>
          <h2 class="title font-heading">Кредитный конвейер «Альфа-Экспресс»</h2>
          <div class="subtitle">Автоматический скоринг по транзакционной активности и проверка кредитной истории</div>
        </div>
      </div>

      <div class="conveyor-stepper">
        <div
          v-for="(s, idx) in pipelineSteps"
          :key="idx"
          :class="['stepper-item', `stepper-item--${s.state}`]"
        >
          <div class="stepper-track-wrap">
            <div
              v-if="idx > 0"
              :class="['stepper-line', 'stepper-line--left', isPrevLineActive(idx) && 'is-active']"
            ></div>
            <div class="stepper-node">
              <svg v-if="s.state === 'done'" class="w-3.5 h-3.5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/>
              </svg>
              <svg v-else-if="s.state === 'rejected'" class="w-3.5 h-3.5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12"/>
              </svg>
              <span v-else>{{ idx + 1 }}</span>
            </div>
            <div
              v-if="idx < pipelineSteps.length - 1"
              :class="['stepper-line', 'stepper-line--right', isNextLineActive(idx) && 'is-active']"
            ></div>
          </div>
          <div class="stepper-info">
            <div class="stepper-title">{{ s.title }}</div>
            <div class="stepper-desc">{{ s.desc }}</div>
          </div>
        </div>
      </div>
    </div>

    <div class="conveyor-view__grid">
      <div class="conveyor-view__score-card conveyor-view__card">
        <div class="flex items-center justify-between pb-3 border-b border-[#E7E8EB]">
          <div>
            <h3 class="text-base font-medium text-[#121213] tracking-tight font-heading mt-0.5">
              Скоринг БКИ <InfoTooltip text="Балл кредитной надежности компании по данным бюро кредитных историй" /> — не решение банка
            </h3>
            <p class="text-[11px] text-[#5F5F66] mt-1">
              {{ scoring?.note || 'Балл показывает уровень риска. Итог по заявке принимается отдельно.' }}
            </p>
          </div>
          <div class="text-right">
            <div class="text-2xl font-semibold font-num text-[#17D055]">{{ score }}</div>
            <div class="text-[10px] text-[#5F5F66]">из 1000, класс {{ riskClass }}</div>
          </div>
        </div>

        <div class="conveyor-view__factors">
          <div v-for="(f, idx) in factors" :key="idx" class="factor-item">
            <div class="factor-item-header">
              <span class="name">
                {{ f.name }}
                <InfoTooltip v-if="f.name.includes('Долговая')" text="Доля выплат по кредитам от выручки (безопасный уровень до 35%)" />
              </span>
              <span :class="['score', factorTone(f.score)]">
                {{ f.score }} / {{ f.maxScore || 1000 }}{{ f.comment ? ` (${f.comment})` : '' }}
              </span>
            </div>
            <div class="factor-item-bar">
              <div
                :class="['fill', f.score >= 850 ? 'fill--high' : f.score >= 650 ? 'fill--medium' : 'fill--low']"
                :style="{ width: factorWidth(f) }"
              ></div>
            </div>
          </div>
        </div>
      </div>

      <div class="conveyor-view__signing-card conveyor-view__card flex flex-col justify-between">
        <div>
          <div class="pb-3 border-b border-[#E7E8EB]">
            <h3 class="text-sm font-medium text-[#121213] mt-0.5 font-heading">
              {{ decisionTitle }}
            </h3>
          </div>

          <div class="conveyor-view__sign-box mt-3 text-xs font-num space-y-1.5">
            <div class="flex justify-between">
              <span class="text-[#5F5F66]">Запрошено:</span>
              <span class="font-semibold text-[#121213]">{{ requestedAmount.toLocaleString('ru-RU') }} ₽</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#5F5F66]">Одобренный лимит:</span>
              <span :class="['font-semibold', isRejected ? 'text-[#EF3124]' : 'text-[#121213]']">
                {{ isRejected ? '—' : `${approvedAmount.toLocaleString('ru-RU')} ₽` }}
              </span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#5F5F66]">Счёт:</span>
              <span class="font-semibold text-[#121213]">{{ primaryAccountMasked }}</span>
            </div>
          </div>

          <ul v-if="decisionReasons.length" class="mt-3 text-xs text-[#5F5F66] space-y-1 list-disc pl-4">
            <li v-for="(r, i) in decisionReasons" :key="i">{{ r }}</li>
          </ul>
          <p v-if="changeReason" class="mt-2 text-xs text-[#FA9313]">{{ changeReason }}</p>

          <div v-if="isRejected" class="mt-4 p-3.5 bg-[#FFF0F0] border border-[#F5C6C6] rounded-xl text-xs text-[#EF3124]">
            Подписание недоступно. Измените сумму или продукт и подайте заявку снова.
          </div>

          <div v-else-if="canSign" class="mt-4 space-y-2">
            <label class="text-xs font-medium text-[#121213] block">
              Код подтверждения (симуляция ПЭП):
            </label>
            <div class="flex gap-2">
              <input
                type="text"
                maxlength="4"
                v-model="confirmCode"
                class="input-alfa w-24 text-center font-num font-semibold text-base tracking-widest text-[#121213]"
              />
              <button @click="handleSign" class="btn-alfa-primary flex-1 text-xs" :disabled="signing">
                {{ signing ? 'Подписание...' : 'Подписать и активировать лимит' }}
              </button>
            </div>
            <div class="text-[11px] text-[#5F5F66]">Реальная SMS не отправляется — код только для демо-сценария.</div>
          </div>

          <div v-else-if="stepDone.issued" class="mt-4 p-3.5 bg-[#DFF8E5] border border-[#BBE8C3] rounded-xl text-xs">
            <div class="text-[#01A53D] font-semibold">
              Лимит {{ approvedAmount.toLocaleString('ru-RU') }} ₽ активирован
            </div>
            <p class="text-[#01A53D] mt-1 text-[11px] leading-relaxed">
              Прогноз пересчитан с учётом доступного лимита. Риск кассового разрыва закрыт.
            </p>
          </div>
        </div>

        <div class="mt-5 pt-3 border-t border-[#E7E8EB] text-center">
          <button @click="retriggerSimulation" class="text-xs text-[#5F5F66] hover:text-[#121213] underline" :disabled="restarting">
            {{ restarting ? 'Перезапуск...' : 'Перезапустить симуляцию (текущая сумма слайдера)' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ConveyorView.scss"></style>
