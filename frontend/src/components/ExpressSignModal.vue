<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'
import InfoTooltip from './InfoTooltip.vue'

const {
  showExpressModal,
  overdraftAmount,
  overdraftTerm,
  companyData,
  primaryAccountMasked,
  startExpressApplication,
  submitCurrentApplication,
  signCurrentApplication,
  activeApplication,
  toast
} = useCabinetState()

type ModalStep = 'request' | 'processing' | 'decision' | 'success'

const step = ref<ModalStep>('request')
const agreeBki = ref(true)
const agreeOffer = ref(true)
const smsCode = ref('1234')
const processingProgress = ref(0)
const errorText = ref('')
let timer: any = null

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

const offerAmount = computed(() => {
  const offer = activeApplication.value?.offer
  return Number(offer?.approvedAmount || overdraftAmount.value)
})

const appStatus = computed(() => String(activeApplication.value?.status || ''))
const isRejected = computed(() => appStatus.value === 'REJECTED')
const isChanged = computed(() => appStatus.value === 'APPROVED_WITH_CHANGES')
const decisionReasons = computed(() => activeApplication.value?.decision?.reasons || [])
const decisionLabel = computed(() => {
  if (isRejected.value) return 'Отказ'
  if (isChanged.value) return 'Одобрено с изменениями'
  if (appStatus.value === 'ISSUED') return 'Выдано'
  return 'Одобрено'
})

function formatAmount(val: number) {
  return `${val.toLocaleString('ru-RU')} ₽`
}

async function sendRequest() {
  if (!agreeBki.value) {
    errorText.value = 'Нужно согласие на запрос в БКИ'
    return
  }
  errorText.value = ''
  step.value = 'processing'
  processingProgress.value = 20

  try {
    await startExpressApplication()
    processingProgress.value = 55
    await submitCurrentApplication()
    processingProgress.value = 100
    timer = setTimeout(() => {
      step.value = 'decision'
    }, 350)
  } catch (err: any) {
    errorText.value = err?.message || 'Ошибка отправки заявки'
    step.value = 'request'
    processingProgress.value = 0
    toast('Не удалось отправить заявку — проверьте бэкенд и моки')
  }
}

async function handleSign() {
  if (!agreeOffer.value || smsCode.value.length < 4) return
  try {
    await signCurrentApplication()
    step.value = 'success'
  } catch (err) {
    toast(err instanceof Error ? err.message : 'Подписание не удалось')
  }
}

function handleFinish() {
  showExpressModal.value = false
  setTimeout(() => {
    step.value = 'request'
    processingProgress.value = 0
    errorText.value = ''
  }, 300)
}

function handleClose() {
  if (timer) clearTimeout(timer)
  showExpressModal.value = false
  setTimeout(() => {
    step.value = 'request'
    processingProgress.value = 0
    errorText.value = ''
  }, 300)
}
</script>

<template>
  <div
    v-if="showExpressModal"
    class="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4 animate-in fade-in duration-150 backdrop-blur-[2px]"
  >
    <div class="alfa-card max-w-lg w-full p-6 shadow-2xl">
      <div class="flex items-center justify-between pb-3 border-b border-[#E7E8EB]">
        <div class="flex items-center gap-2.5">
          <svg viewBox="0 0 24 24" class="w-6 h-6 shrink-0 fill-current text-alfa-red" aria-label="Alfa-Bank">
            <path d="M11.9829 5.01168L7.87617 17.0001H10.1583L11.0026 14.4365H15.0135L15.8578 17.0001H18.1399L14.0332 5.01168H11.9829ZM11.6033 12.6288L13.008 8.3512L14.4128 12.6288H11.6033Z"/>
            <path d="M5.5 19H18.5V22H5.5V19Z"/>
          </svg>
          <div>
            <h3 class="text-sm font-medium text-[#121213] tracking-tight font-heading">
              <span v-if="step === 'request'">Запрос на финансирование</span>
              <span v-else-if="step === 'processing'">Кредитный конвейер</span>
              <span v-else-if="step === 'decision'">Решение банка</span>
              <span v-else>Лимит подключен</span>
            </h3>
            <div class="text-[11px] text-[#5F5F66]">
              {{ companyData.name || 'Организация' }}, {{ primaryAccountMasked || 'р/с' }}
            </div>
          </div>
        </div>
        <button @click="handleClose" class="text-[#5F5F66] hover:text-[#121213] p-1 rounded-md" aria-label="Закрыть">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <div v-if="step === 'request'" class="space-y-4 mt-4">
        <div class="p-3.5 bg-[#F2F3F5] rounded-xl text-xs space-y-2 font-num">
          <div class="flex justify-between items-center">
            <span class="text-[#5F5F66]">Продукт:</span>
            <span class="font-medium text-[#121213]">Овердрафт «Экспресс»</span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-[#5F5F66]">Запрашиваемый лимит:</span>
            <span class="font-semibold text-alfa-red text-sm">{{ formatAmount(overdraftAmount) }}</span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-[#5F5F66]">Срок пользования:</span>
            <span class="font-medium text-[#121213]">{{ overdraftTerm }} дней</span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-[#5F5F66]">Переплата:</span>
            <span class="font-medium text-[#121213]">{{ costOverdraft }}</span>
          </div>
        </div>

        <label class="flex items-start gap-2.5 text-xs cursor-pointer">
          <input v-model="agreeBki" type="checkbox" class="mt-0.5 rounded text-[#EF3124]" />
          <span>Согласие на получение кредитного отчета Скоринг БКИ <InfoTooltip text="Балл кредитной надежности компании по данным бюро кредитных историй" /> и обработку данных заявки.</span>
        </label>
        <div v-if="errorText" class="text-xs text-[#EF3124]">{{ errorText }}</div>

        <div class="flex justify-end gap-2.5 pt-2">
          <button @click="handleClose" class="btn-alfa-secondary text-xs">Отмена</button>
          <button @click="sendRequest" class="btn-alfa-primary text-xs" :disabled="!agreeBki">
            Отправить в конвейер
          </button>
        </div>
      </div>

      <div v-else-if="step === 'processing'" class="mt-5 space-y-3">
        <div class="text-xs text-[#5F5F66]">Проверки компании, БКИ и скоринг...</div>
        <div class="h-2 bg-[#EDEEF0] rounded-full overflow-hidden">
          <div class="h-full bg-[#EF3124] transition-all" :style="{ width: processingProgress + '%' }"></div>
        </div>
        <div class="text-[11px] font-num text-[#121213]">{{ processingProgress }}%</div>
      </div>

      <div v-else-if="step === 'decision'" class="mt-4 space-y-4">
        <div class="p-3.5 rounded-xl border border-[#E7E8EB] bg-[#F8F9FA] text-xs space-y-2">
          <div class="font-medium text-[#121213]">
            Решение: {{ decisionLabel }}
          </div>
          <div v-if="!isRejected" class="font-num">
            Одобренный лимит:
            <strong :class="isChanged ? 'text-[#FA9313]' : 'text-[#17D055]'">{{ formatAmount(offerAmount) }}</strong>
            <span v-if="isChanged" class="text-[#5F5F66] ml-1">
              (запрошено {{ formatAmount(overdraftAmount) }})
            </span>
          </div>
          <div class="text-[#5F5F66]">
            {{ activeApplication?.statusMessage || decisionReasons[0] || 'Можно подписать предложение банка' }}
          </div>
          <ul v-if="decisionReasons.length > 1" class="text-[#5F5F66] list-disc pl-4 space-y-0.5">
            <li v-for="(r, i) in decisionReasons.slice(1)" :key="i">{{ r }}</li>
          </ul>
        </div>

        <template v-if="!isRejected">
          <label class="flex items-start gap-2.5 text-xs cursor-pointer">
            <input v-model="agreeOffer" type="checkbox" class="mt-0.5 rounded text-[#EF3124]" />
            <span>Принимаю условия оферты и подтверждаю простой электронной подписью (симуляция).</span>
          </label>
          <div>
            <label class="text-xs text-[#5F5F66] font-medium">Код подтверждения</label>
            <input v-model="smsCode" class="input-alfa w-full mt-1 font-num" maxlength="6" />
          </div>
        </template>

        <div class="flex justify-end gap-2.5">
          <button @click="handleClose" class="btn-alfa-secondary text-xs">
            {{ isRejected ? 'Закрыть' : 'Позже' }}
          </button>
          <button
            v-if="!isRejected"
            @click="handleSign"
            class="btn-alfa-primary text-xs"
            :disabled="!agreeOffer"
          >
            Подписать и открыть лимит
          </button>
        </div>
      </div>

      <div v-else class="mt-5 space-y-4 text-center">
        <div class="text-sm font-medium text-[#121213] font-heading">Лимит овердрафта открыт</div>
        <div class="text-xs text-[#5F5F66]">
          {{ formatAmount(offerAmount) }} доступны на счётe {{ primaryAccountMasked || '' }}
        </div>
        <button @click="handleFinish" class="btn-alfa-primary text-xs py-2 px-5">Готово</button>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ExpressSignModal.scss"></style>
