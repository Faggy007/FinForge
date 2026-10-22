<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  isOverdraftActive,
  overdraftAmount,
  activeApplication,
  companyData,
  startExpressApplication,
  submitCurrentApplication,
  signCurrentApplication,
  toast
} = useCabinetState()

const smsCode = ref('1234')
const signing = ref(false)
const restarting = ref(false)

const status = computed(() => String(activeApplication.value?.status || (isOverdraftActive.value ? 'ISSUED' : 'APPROVED')))
const approvedAmount = computed(() => {
  const offer = activeApplication.value?.offer
  return Number(offer?.approvedAmount || overdraftAmount.value)
})
const score = computed(() => Number(activeApplication.value?.score || activeApplication.value?.scoring?.score || 842))

const stepDone = computed(() => {
  const s = status.value
  return {
    draft: true,
    checks: ['SUBMITTED', 'IN_REVIEW', 'APPROVED', 'APPROVED_WITH_CHANGES', 'ISSUED', 'REJECTED'].includes(s) || !!activeApplication.value,
    scoring: ['APPROVED', 'APPROVED_WITH_CHANGES', 'ISSUED', 'REJECTED'].includes(s) || isOverdraftActive.value,
    approved: ['APPROVED', 'APPROVED_WITH_CHANGES', 'ISSUED'].includes(s) || isOverdraftActive.value,
    signed: s === 'ISSUED' || isOverdraftActive.value,
    issued: s === 'ISSUED' || isOverdraftActive.value
  }
})

async function handleSign() {
  if (smsCode.value.length < 4) {
    toast('Введите код из СМС')
    return
  }
  signing.value = true
  try {
    if (!activeApplication.value || !['APPROVED', 'APPROVED_WITH_CHANGES', 'ISSUED'].includes(status.value)) {
      await startExpressApplication()
      await submitCurrentApplication()
    }
    if (status.value !== 'ISSUED') {
      await signCurrentApplication()
    }
    toast('Договор подписан простой электронной подписью (СМС). Средства зачислены.')
  } catch (err: any) {
    console.warn(err)
    toast(err?.message || 'Подписание не удалось')
  } finally {
    signing.value = false
  }
}

async function retriggerSimulation() {
  restarting.value = true
  try {
    await startExpressApplication()
    await submitCurrentApplication()
    toast(`Симуляция скоринга перезапущена. Балл: ${score.value} / 1000.`)
  } catch {
    toast('Не удалось перезапустить симуляцию')
  } finally {
    restarting.value = false
  }
}
</script>

<template>
  <div class="conveyor-view">
    <div class="conveyor-view__card">
      <h2 class="conveyor-view__title">
        Сквозной кредитный конвейер Альфа-Банка
      </h2>
      <div class="conveyor-view__pipeline">
        <div class="conveyor-view__pipeline-step conveyor-view__pipeline-step--done">
          <div class="step-num">1. ЧЕРНОВИК</div>
          <div class="step-desc">Сформирован</div>
        </div>
        <div
          :class="[
            'conveyor-view__pipeline-step',
            stepDone.checks ? 'conveyor-view__pipeline-step--done' : 'conveyor-view__pipeline-step--current'
          ]"
        >
          <div class="step-num">2. ПРОВЕРКА ДАННЫХ</div>
          <div class="step-desc">ФНС пройден</div>
        </div>
        <div
          :class="[
            'conveyor-view__pipeline-step',
            stepDone.scoring ? 'conveyor-view__pipeline-step--done' : stepDone.checks ? 'conveyor-view__pipeline-step--current' : 'conveyor-view__pipeline-step--pending'
          ]"
        >
          <div class="step-num">3. СКОРИНГ</div>
          <div class="step-desc">Скор: {{ score }} / 1000</div>
        </div>
        <div
          :class="[
            'conveyor-view__pipeline-step',
            stepDone.approved ? 'conveyor-view__pipeline-step--done' : stepDone.scoring ? 'conveyor-view__pipeline-step--current' : 'conveyor-view__pipeline-step--pending'
          ]"
        >
          <div class="step-num">4. ОДОБРЕНО</div>
          <div class="step-desc">Лимит: {{ approvedAmount.toLocaleString('ru-RU') }} ₽</div>
        </div>
        <div
          :class="[
            'conveyor-view__pipeline-step',
            stepDone.signed ? 'conveyor-view__pipeline-step--done' : stepDone.approved ? 'conveyor-view__pipeline-step--current' : 'conveyor-view__pipeline-step--pending'
          ]"
        >
          <div class="step-num">5. ПОДПИСАНИЕ</div>
          <div class="step-desc">
            {{ stepDone.signed ? 'Подписано СМС' : 'Ожидает подписи' }}
          </div>
        </div>
        <div
          :class="[
            'conveyor-view__pipeline-step',
            stepDone.issued ? 'conveyor-view__pipeline-step--done' : 'conveyor-view__pipeline-step--pending'
          ]"
        >
          <div class="step-num">6. ВЫДАЧА</div>
          <div class="step-desc">
            {{ stepDone.issued ? 'Лимит открыт' : 'После подписания' }}
          </div>
        </div>
      </div>
    </div>

    <div class="conveyor-view__grid">
      <div class="conveyor-view__score-card conveyor-view__card">
        <div class="flex items-center justify-between pb-3 border-b border-[#E7E8EB]">
          <div>
            <div class="text-[10px] font-semibold uppercase tracking-wider text-[#17D055]">Автоматический скоринг</div>
            <h3 class="text-base font-medium text-[#121213] tracking-tight font-heading mt-0.5">
              Скоркарта риска компании
            </h3>
          </div>
          <div class="text-right">
            <div class="text-2xl font-semibold font-num text-[#17D055]">{{ score }}</div>
            <div class="text-[10px] text-[#5F5F66]">из 1000 баллов (класс А)</div>
          </div>
        </div>

        <div class="conveyor-view__factors">
          <div class="factor-item">
            <div class="factor-item-header">
              <span class="name">Платежная дисциплина по счетам Альфа-Банка (4 года):</span>
              <span class="score text-[#17D055]">950 / 1000 (высокая)</span>
            </div>
            <div class="factor-item-bar">
              <div class="fill fill--high" style="width: 95%"></div>
            </div>
          </div>

          <div class="factor-item">
            <div class="factor-item-header">
              <span class="name">Стабильность выручки (эквайринг + контрагенты):</span>
              <span class="score text-[#17D055]">880 / 1000</span>
            </div>
            <div class="factor-item-bar">
              <div class="fill fill--high" style="width: 88%"></div>
            </div>
          </div>

          <div class="factor-item">
            <div class="factor-item-header">
              <span class="name">Долговая нагрузка DSR (с учетом нового овердрафта):</span>
              <span class="score text-[#FA9313]">740 / 1000 (умеренно)</span>
            </div>
            <div class="factor-item-bar">
              <div class="fill fill--medium" style="width: 74%"></div>
            </div>
          </div>

          <div class="factor-item">
            <div class="factor-item-header">
              <span class="name">Проверка учредителей и директора по ФНС/ФССП:</span>
              <span class="score text-[#17D055]">920 / 1000 (чисто)</span>
            </div>
            <div class="factor-item-bar">
              <div class="fill fill--high" style="width: 92%"></div>
            </div>
          </div>
        </div>
      </div>

      <div class="conveyor-view__signing-card conveyor-view__card flex flex-col justify-between">
        <div>
          <div class="pb-3 border-b border-[#E7E8EB]">
            <div class="text-[10px] font-semibold uppercase text-[#EF3124]">Шаг 5 из 6</div>
            <h3 class="text-sm font-medium text-[#121213] uppercase tracking-wide mt-0.5 font-heading">
              Подписание договора кодом из СМС
            </h3>
          </div>
          <div class="conveyor-view__sign-box mt-3 text-xs font-num">
            <div class="flex justify-between">
              <span class="text-[#5F5F66]">Лимит овердрафта:</span>
              <span class="font-semibold text-[#121213]">{{ approvedAmount.toLocaleString('ru-RU') }} ₽</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#5F5F66]">Ставка годовых:</span>
              <span class="font-semibold text-[#121213]">14.5%</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#5F5F66]">Счет зачисления:</span>
              <span class="font-semibold text-[#121213]">{{ companyData.accountNumber || 'счет •4821' }}</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#5F5F66]">Статус заявки:</span>
              <span class="font-semibold text-[#121213]">{{ status }}</span>
            </div>
          </div>

          <div v-if="!stepDone.issued" class="mt-4 space-y-2">
            <label class="text-xs font-medium text-[#121213] block">
              Код подтверждения из СМС:
            </label>
            <div class="flex gap-2">
              <input
                type="text"
                maxlength="4"
                v-model="smsCode"
                class="input-alfa w-24 text-center font-num font-semibold text-base tracking-widest text-[#121213]"
              />
              <button @click="handleSign" class="btn-alfa-primary flex-1 text-xs" :disabled="signing">
                {{ signing ? 'Подписание...' : 'Подписать и активировать лимит' }}
              </button>
            </div>
            <div class="text-[11px] text-[#5F5F66]">СМС отправлено на номер генерального директора: +7 (913) •••-45-89</div>
          </div>

          <div v-else class="mt-4 p-3.5 bg-[#DFF8E5] border border-[#BBE8C3] rounded-xl text-xs">
            <div class="text-[#01A53D] font-semibold">Лимит овердрафта {{ approvedAmount.toLocaleString('ru-RU') }} ₽ успешно активирован!</div>
            <p class="text-[#01A53D] mt-1 text-[11px] leading-relaxed">
              Платежи компании будут исполнены без задержек. Риск кассового разрыва ликвидирован.
            </p>
          </div>
        </div>

        <div class="mt-5 pt-3 border-t border-[#E7E8EB] text-center">
          <button @click="retriggerSimulation" class="text-xs text-[#5F5F66] hover:text-[#121213] underline" :disabled="restarting">
            {{ restarting ? 'Перезапуск...' : 'Перезапустить симуляцию скоринга' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ConveyorView.scss"></style>
