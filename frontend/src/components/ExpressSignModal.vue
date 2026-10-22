<script setup lang="ts">
import { ref, computed } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  showExpressModal,
  overdraftAmount,
  overdraftTerm,
  activateOverdraft
} = useCabinetState()

type ModalStep = 'request' | 'processing' | 'decision' | 'success'

const step = ref<ModalStep>('request')
const agreeBki = ref(true)
const agreeOffer = ref(true)
const smsCode = ref('1234')
const processingProgress = ref(0)
let timer: any = null

const costOverdraft = computed(() => {
  const cost = Math.round(overdraftAmount.value * 0.145 * (overdraftTerm.value / 365))
  return `~${cost.toLocaleString('ru-RU')} ₽`
})

function formatAmount(val: number) {
  return `${val.toLocaleString('ru-RU')} ₽`
}

function sendRequest() {
  step.value = 'processing'
  processingProgress.value = 15

  timer = setTimeout(() => {
    processingProgress.value = 65
    timer = setTimeout(() => {
      processingProgress.value = 100
      timer = setTimeout(() => {
        step.value = 'decision'
      }, 400)
    }, 700)
  }, 600)
}

function handleSign() {
  activateOverdraft()
  step.value = 'success'
}

function handleFinish() {
  showExpressModal.value = false
  setTimeout(() => {
    step.value = 'request'
    processingProgress.value = 0
  }, 300)
}

function handleClose() {
  if (timer) clearTimeout(timer)
  showExpressModal.value = false
  setTimeout(() => {
    step.value = 'request'
    processingProgress.value = 0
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
              ООО «Вектор» · р/с •4821
            </div>
          </div>
        </div>
        <button @click="handleClose" class="text-xs text-[#5F5F66] hover:text-[#121213] font-bold p-1">✕</button>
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
            <span class="text-[#5F5F66]">Цель:</span>
            <span class="font-medium text-[#121213]">Покрытие кассового разрыва (03.11)</span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-[#5F5F66]">Счет обслуживания:</span>
            <span class="font-medium text-[#121213]">40702810900000004821</span>
          </div>
        </div>

        <div class="p-3 bg-[#F8F9FA] border border-[#E7E8EB] rounded-xl text-[11px] space-y-1 text-[#5F5F66]">
          <div>Данные организации предзаполнены из учетной карточки Альфа-Бизнес.</div>
          <div>Справки и финансовая отчетность не требуются.</div>
        </div>

        <label class="flex items-start gap-2.5 text-xs text-[#121213] cursor-pointer">
          <input type="checkbox" v-model="agreeBki" class="mt-0.5 accent-alfa-red" />
          <span class="leading-relaxed">
            Подтверждаю актуальность реквизитов и даю согласие на запрос кредитного отчета в БКИ и оценку финансового состояния компании
          </span>
        </label>

        <div class="pt-2 flex justify-end gap-2 border-t border-[#E7E8EB]">
          <button @click="handleClose" class="btn-alfa-secondary text-xs">Отмена</button>
          <button
            @click="sendRequest"
            :disabled="!agreeBki"
            class="btn-alfa-accent text-xs py-2 px-4"
          >
            Отправить запрос в Альфа-Банк
          </button>
        </div>
      </div>

      <div v-else-if="step === 'processing'" class="py-6 space-y-5 text-center">
        <div>
          <div class="text-xs text-alfa-slate font-num uppercase tracking-wider">
            Запрос № REQ-2026-9042
          </div>
          <div class="text-sm font-medium text-alfa-dark-text mt-1 font-heading">
            Банк проводит автоматический скоринг заявки
          </div>
        </div>

        <div class="w-full bg-[#EDEEF0] h-1.5 rounded-full overflow-hidden">
          <div
            class="bg-alfa-red h-full transition-all duration-500 ease-out"
            :style="{ width: `${processingProgress}%` }"
          ></div>
        </div>

        <div class="text-left bg-[#F2F3F5] p-3.5 rounded-xl space-y-2 text-xs font-num">
          <div class="flex items-center justify-between">
            <span class="text-alfa-slate">1. Проверка стоп-факторов и ФНС:</span>
            <span class="text-[#01A53D] font-medium" v-if="processingProgress >= 20">Пройдено</span>
            <span class="text-alfa-slate" v-else>Проверка...</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="text-alfa-slate">2. Анализ кредитной истории в БКИ:</span>
            <span class="text-[#01A53D] font-medium" v-if="processingProgress >= 60">Зеленый коридор</span>
            <span class="text-alfa-slate" v-else>Ожидание...</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="text-alfa-slate">3. Скоринг оборотов компании:</span>
            <span class="text-[#01A53D] font-medium" v-if="processingProgress >= 90">842 / 1000 баллов</span>
            <span class="text-alfa-slate" v-else>Ожидание...</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="text-alfa-slate">4. Формирование индивидуальной оферты:</span>
            <span class="text-[#01A53D] font-medium" v-if="processingProgress === 100">Готово</span>
            <span class="text-alfa-slate" v-else>Ожидание...</span>
          </div>
        </div>

        <div class="text-[11px] text-alfa-slate">
          Обработка занимает до 2 секунд · Решение формируется автоматически
        </div>
      </div>

      <div v-else-if="step === 'decision'" class="space-y-4 mt-4">
        <div class="p-3.5 bg-[#F2F3F5] rounded-xl text-xs space-y-2 font-num">
          <div class="flex justify-between items-center">
            <span class="text-alfa-slate">Статус решения:</span>
            <span class="font-medium text-[#01A53D]">Одобрено Альфа-Банком</span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-alfa-slate">Одобренный лимит:</span>
            <span class="font-semibold text-alfa-dark-text text-sm">{{ formatAmount(overdraftAmount) }}</span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-alfa-slate">Процентная ставка:</span>
            <span class="font-medium text-alfa-dark-text">14.5% годовых</span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-alfa-slate">Расчетная переплата:</span>
            <span class="font-medium text-alfa-dark-text">{{ costOverdraft }} за {{ overdraftTerm }} дней</span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-alfa-slate">Порядок погашения:</span>
            <span class="font-medium text-alfa-dark-text">Автоматически с поступлений выручки</span>
          </div>
        </div>

        <div class="p-3 bg-[#F8F9FA] border border-[#E7E8EB] rounded-xl text-xs flex justify-between items-center">
          <div>
            <div class="font-medium text-alfa-dark-text">Индивидуальные условия договора</div>
            <div class="text-[11px] text-alfa-slate">Оферта № ОВ-2026-9042 от 22.10.2026</div>
          </div>
          <button class="text-xs text-alfa-red hover:underline font-medium">Скачать PDF</button>
        </div>

        <label class="flex items-start gap-2.5 text-xs text-[#121213] cursor-pointer">
          <input type="checkbox" v-model="agreeOffer" class="mt-0.5 accent-alfa-red" />
          <span class="leading-relaxed">
            Ознакомлен и согласен с индивидуальными условиями кредитного договора овердрафта и тарифами банка
          </span>
        </label>

        <div class="space-y-2 text-xs pt-1">
          <label class="font-medium text-alfa-dark-text block">
            Код подтверждения из СМС:
          </label>
          <div class="flex gap-2">
            <input
              type="text"
              maxlength="4"
              v-model="smsCode"
              class="input-alfa w-24 text-center font-num font-semibold text-base tracking-widest text-[#121213]"
            />
            <button
              @click="handleSign"
              :disabled="!agreeOffer || smsCode.length < 4"
              class="btn-alfa-accent flex-1 text-xs py-2"
            >
              Подписать договор и открыть лимит
            </button>
          </div>
          <div class="text-[11px] text-alfa-slate">
            СМС с кодом подтверждения отправлено директору: +7 (913) •••-45-89
          </div>
        </div>
      </div>

      <div v-else class="py-4 space-y-4">
        <div class="p-4 bg-[#F2F3F5] rounded-xl text-xs space-y-2 font-num">
          <div class="font-medium text-sm text-[#01A53D]">
            Лимит овердрафта успешно подключен к расчетному счету
          </div>
          <div class="text-alfa-slate leading-relaxed">
            Кредитный лимит {{ formatAmount(overdraftAmount) }} активирован для р/с 40702810900000004821. Плановые платежи в пользу ООО «СеверСталь» и ЕНП защищены от срыва, кассовый разрыв ликвидирован.
          </div>
        </div>

        <div class="flex justify-end pt-2 border-t border-[#E7E8EB]">
          <button @click="handleFinish" class="btn-alfa-primary text-xs py-2 px-5">
            Перейти к дашборду
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ExpressSignModal.scss"></style>
