<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { activeScenario, isOverdraftActive } = useCabinetState()
</script>

<template>
  <div 
    id="findingBanner" 
    :class="[
      'bg-white rounded-lg border p-5 shadow-xs transition-colors',
      isOverdraftActive ? 'border-[#B2E5D0] bg-[#FAFCFB]' : 'border-[#E4E6EA]'
    ]"
  >
    <div class="text-xs text-[#505759] font-medium">
      {{ isOverdraftActive ? 'Статус мониторинга ликвидности' : 'Прогноз дефицита за 12 дней (финансовый мониторинг)' }}
    </div>

    <div v-if="!isOverdraftActive && activeScenario === 'gap'">
      <h1 class="text-xl sm:text-2xl font-black text-[#000000] mt-1.5 tracking-tight font-heading">
        03 ноября прогнозируется <span class="alfa-fundament text-[#EF3124]">кассовый разрыв</span> 860 000 ₽
      </h1>
      <p class="text-xs sm:text-sm text-[#505759] mt-1.5 max-w-4xl leading-relaxed">
        <strong>Факторы риска:</strong> списание 1 240 000 ₽ за металлопрокат (ООО «СеверСталь», 28 октября) + налог ЕНП 420 000 ₽ при задержке дебиторки ООО «Вектор-Снаб» на 14 дней (ожидается только 08 ноября).
      </p>
    </div>

    <div v-else-if="isOverdraftActive">
      <h1 class="text-xl sm:text-2xl font-black text-[#00A86B] mt-1.5 tracking-tight font-heading">
        Кассовый разрыв 03 ноября успешно ликвидирован
      </h1>
      <p class="text-xs sm:text-sm text-[#505759] mt-1.5 max-w-4xl leading-relaxed">
        <strong>Статус:</strong> Лимит овердрафта 860 000 ₽ зачислен на расчетный счет. Все платежи обеспечены день в день без просрочек.
      </p>
    </div>

    <div v-else-if="activeScenario === 'stable'">
      <h1 class="text-xl sm:text-2xl font-black text-[#00A86B] mt-1.5 tracking-tight font-heading">
        Финансовое состояние в норме: запас ликвидности на 48 дней
      </h1>
      <p class="text-xs sm:text-sm text-[#505759] mt-1.5 max-w-4xl leading-relaxed">
        Все обязательства обеспечены остатками и регулярным потоком эквайринга. Рисков кассового разрыва не выявлено.
      </p>
    </div>

    <div v-else>
      <h1 class="text-xl sm:text-2xl font-black text-[#0B1F35] mt-1.5 tracking-tight font-heading">
        Инвестиционный кейс: Закупка оборудования (3 500 000 ₽)
      </h1>
      <p class="text-xs sm:text-sm text-[#505759] mt-1.5 max-w-4xl leading-relaxed">
        <strong>Модель:</strong> Инвестиционный кредит на 36 месяцев под 14.9%. Окупаемость проекта: 22 месяца, прирост чистой прибыли: +420 000 ₽/мес.
      </p>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ProactiveBanner.scss"></style>
