<script setup lang="ts">
import { ref } from 'vue'
import { useCabinetState } from '../composables/useCabinetState'

const {
  isOverdraftActive,
  overdraftAmount,
  activateOverdraft,
  toast
} = useCabinetState()

const smsCode = ref('1234')

function handleSign() {
  activateOverdraft()
  toast('Договор подписан простой электронной подписью (СМС). Средства зачислены.')
}

function retriggerSimulation() {
  isOverdraftActive.value = false
  toast('Симуляция скоринга перезапущена. Балл: 842 / 1000.')
}
</script>

<template>
  <div class="space-y-5">
    <div class="alfa-card p-5">
      <h2 class="text-xs font-black text-[#0B1F35] uppercase tracking-wide font-heading">
        Сквозной кредитный конвейер Альфа-Банка
      </h2>
      <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 mt-3 text-xs">
        <div class="p-2.5 rounded-lg border border-[#B2E5D0] bg-[#EAF7EE] text-center">
          <div class="font-bold text-[#00A86B] font-num text-[11px]">1. ЧЕРНОВИК</div>
          <div class="text-[10px] text-[#00A86B] mt-0.5">Сформирован</div>
        </div>
        <div class="p-2.5 rounded-lg border border-[#B2E5D0] bg-[#EAF7EE] text-center">
          <div class="font-bold text-[#00A86B] font-num text-[11px]">2. ПРОВЕРКА ДАННЫХ</div>
          <div class="text-[10px] text-[#00A86B] mt-0.5">ФНС пройден</div>
        </div>
        <div class="p-2.5 rounded-lg border border-[#B2E5D0] bg-[#EAF7EE] text-center">
          <div class="font-bold text-[#00A86B] font-num text-[11px]">3. СКОРИНГ</div>
          <div class="text-[10px] text-[#00A86B] mt-0.5">Скор: 842 / 1000</div>
        </div>
        <div class="p-2.5 rounded-lg border border-[#B2E5D0] bg-[#EAF7EE] text-center">
          <div class="font-bold text-[#00A86B] font-num text-[11px]">4. ОДОБРЕНО</div>
          <div class="text-[10px] text-[#00A86B] mt-0.5">Лимит: {{ overdraftAmount.toLocaleString('ru-RU') }} ₽</div>
        </div>
        <div
          :class="[
            'p-2.5 rounded-lg border text-center transition-all',
            isOverdraftActive ? 'border-[#B2E5D0] bg-[#EAF7EE]' : 'border-[#FED7D7] bg-[#FFF5F5]'
          ]"
        >
          <div :class="['font-bold font-num text-[11px]', isOverdraftActive ? 'text-[#00A86B]' : 'text-[#EF3124]']">
            5. ПОДПИСАНИЕ
          </div>
          <div :class="['text-[10px] mt-0.5', isOverdraftActive ? 'text-[#00A86B]' : 'text-[#EF3124]']">
            {{ isOverdraftActive ? 'Подписано СМС' : 'Ожидает СМС' }}
          </div>
        </div>
        <div
          :class="[
            'p-2.5 rounded-lg border text-center transition-all',
            isOverdraftActive ? 'border-[#B2E5D0] bg-[#EAF7EE] text-[#00A86B]' : 'border-[#E4E6EA] bg-[#F8F9FA] text-[#505759]'
          ]"
        >
          <div class="font-bold font-num text-[11px]">6. МОНИТОРИНГ</div>
          <div class="text-[10px] mt-0.5">
            {{ isOverdraftActive ? 'Лимит активен' : 'После зачисления' }}
          </div>
        </div>
      </div>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5">
      <div class="lg:col-span-7 alfa-card p-5">
        <div class="flex items-center justify-between pb-3 border-b border-[#E4E6EA]">
          <div>
            <h3 class="text-sm font-black text-[#0B1F35] uppercase tracking-wide font-heading">
              Объяснимая скоркарта риска (Explainable Scorecard)
            </h3>
            <p class="text-xs text-[#505759] mt-0.5">Формула: 0.35×БКИ + 0.30×Обороты + 0.20×DSR + 0.15×ФНС</p>
          </div>
          <div class="text-right">
            <div class="text-[10px] font-bold uppercase text-[#505759]">Итоговый балл</div>
            <div class="text-xl font-black font-num text-[#00A86B]">842 <span class="text-xs text-[#505759]">/ 1000</span></div>
          </div>
        </div>
        <div class="space-y-3 mt-3 text-xs">
          <div class="p-3 bg-[#F8F9FA] rounded-lg border border-[#E4E6EA]">
            <div class="flex justify-between items-center">
              <span class="font-bold text-[#0B1F35]">1. Кредитная история (БКИ)</span>
              <span class="font-num font-bold text-[#00A86B]">+320 / 350</span>
            </div>
            <div class="text-[11px] text-[#505759] mt-1">4 года без просрочек, индекс дисциплины 98/100</div>
          </div>
          <div class="p-3 bg-[#F8F9FA] rounded-lg border border-[#E4E6EA]">
            <div class="flex justify-between items-center">
              <span class="font-bold text-[#0B1F35]">2. Обороты по расчетному счету</span>
              <span class="font-num font-bold text-[#00A86B]">+280 / 300</span>
            </div>
            <div class="text-[11px] text-[#505759] mt-1">Среднемесячные поступления 4 820 000 ₽ от 12 проверенных контрагентов</div>
          </div>
          <div class="p-3 bg-[#F8F9FA] rounded-lg border border-[#E4E6EA]">
            <div class="flex justify-between items-center">
              <span class="font-bold text-[#0B1F35]">3. Долговая нагрузка (DSR)</span>
              <span class="font-num font-bold text-[#00A86B]">+190 / 200</span>
            </div>
            <div class="text-[11px] text-[#505759] mt-1">Коэффициент 18.4% находится в зеленом коридоре безопасности (&lt; 35%)</div>
          </div>
          <div class="p-3 bg-[#F8F9FA] rounded-lg border border-[#E4E6EA]">
            <div class="flex justify-between items-center">
              <span class="font-bold text-[#0B1F35]">4. Юридическая чистота и ФНС</span>
              <span class="font-num font-bold text-[#00A86B]">+52 / 150</span>
            </div>
            <div class="text-[11px] text-[#505759] mt-1">Арбитражные иски отсутствуют, блокировок ФНС нет, юрлицу более 4 лет</div>
          </div>
        </div>
      </div>

      <div class="lg:col-span-5 alfa-card p-5 flex flex-col justify-between">
        <div>
          <div class="pb-3 border-b border-[#E4E6EA]">
            <div class="text-[10px] font-bold uppercase text-[#EF3124]">Шаг 5 из 6</div>
            <h3 class="text-sm font-black text-[#0B1F35] uppercase tracking-wide mt-0.5 font-heading">
              Подписание договора кодом из СМС
            </h3>
          </div>
          <div class="mt-3 p-3 bg-[#F8F9FA] border border-[#E4E6EA] rounded-lg text-xs space-y-1.5 font-num">
            <div class="flex justify-between">
              <span class="text-[#505759]">Лимит овердрафта:</span>
              <span class="font-bold text-[#0B1F35]">{{ overdraftAmount.toLocaleString('ru-RU') }} ₽</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Ставка годовых:</span>
              <span class="font-bold text-[#0B1F35]">14.5%</span>
            </div>
            <div class="flex justify-between">
              <span class="text-[#505759]">Счет зачисления:</span>
              <span class="font-bold text-[#0B1F35]">счет •4821 (Альфа-Банк)</span>
            </div>
          </div>

          <div v-if="!isOverdraftActive" class="mt-4 space-y-2">
            <label class="text-xs font-bold text-[#0B1F35] block">
              Код подтверждения из СМС:
            </label>
            <div class="flex gap-2">
              <input
                type="text"
                maxlength="4"
                v-model="smsCode"
                class="input-alfa w-24 text-center font-num font-bold text-base tracking-widest text-[#0B1F35]"
              />
              <button @click="handleSign" class="btn-alfa-primary flex-1 text-xs">
                Подписать и активировать лимит
              </button>
            </div>
            <div class="text-[11px] text-[#505759]">СМС отправлено на номер генерального директора: +7 (913) •••-45-89</div>
          </div>

          <div v-else class="mt-4 p-3 bg-[#EAF7EE] border border-[#B2E5D0] rounded-lg text-xs">
            <div class="text-[#00A86B] font-bold">Лимит овердрафта {{ overdraftAmount.toLocaleString('ru-RU') }} ₽ успешно активирован!</div>
            <p class="text-[#00A86B] mt-1 text-[11px] leading-relaxed">
              Платежи компании (включая счет ООО «СеверСталь») будут исполнены без задержек. Риск кассового разрыва ликвидирован.
            </p>
          </div>
        </div>

        <div class="mt-5 pt-3 border-t border-[#E4E6EA] text-center">
          <button @click="retriggerSimulation" class="text-xs text-[#505759] hover:text-[#0B1F35] underline">
            Перезапустить симуляцию скоринга
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ConveyorView.scss"></style>
