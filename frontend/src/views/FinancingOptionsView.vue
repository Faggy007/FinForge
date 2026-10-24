<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '../api'
import { useCabinetState } from '../composables/useCabinetState'

const { activeTab, activeApplication, currentApplicationId, toast, formatMoney } = useCabinetState()
const recommendation = ref<any>(null)
const options = ref<any[]>([])
const loading = ref(true)
const submitting = ref('')
const error = ref('')

async function loadOptions() {
  loading.value = true
  error.value = ''
  try {
    const response = await api.getRecommendations()
    const actionable = response.items.find((item: any) => item.suggestedAction === 'COMPARE_FINANCING_OPTIONS')
    const growth = response.items.find((item: any) => item.suggestedAction === 'CREATE_DEVELOPMENT_INTENT')
    recommendation.value = actionable || growth || response.items[0]
    if (!recommendation.value) return
    if (recommendation.value.suggestedAction === 'CREATE_DEVELOPMENT_INTENT') {
      const intent: any = await api.createIntent({
        purpose: recommendation.value.purpose,
        requestedAmount: recommendation.value.suggestedAmount,
        description: recommendation.value.title,
      })
      options.value = (await api.searchOptions({ intentId: intent.intentId })).options
    } else if (recommendation.value.suggestedAmount > 0) {
      options.value = (await api.searchOptions({ recommendationId: recommendation.value.recommendationId })).options
    }
  } catch (caught) {
    error.value = caught instanceof Error ? caught.message : 'Не удалось получить продукты банка'
  } finally {
    loading.value = false
  }
}

async function choose(option: any) {
  submitting.value = option.optionId
  try {
    const simulation: any = await api.createSimulation({
      ...option,
      amount: option.suggestedAmount,
      purpose: recommendation.value.purpose,
    })
    const draft: any = await api.createDraft({
      simulationId: simulation.simulationId,
      purpose: recommendation.value.purpose,
      purposeDescription: recommendation.value.title,
      source: 'RECOMMENDATION',
    })
    currentApplicationId.value = draft.applicationId
    activeApplication.value = draft.application
    toast('Черновик заявки заполнен по рекомендации и продукту банка')
    activeTab.value = 'application'
  } catch (caught: any) {
    toast(caught?.message || 'Не удалось создать заявку')
  } finally {
    submitting.value = ''
  }
}

onMounted(loadOptions)
</script>

<template>
  <div class="solutions-view">
    <div class="solutions-view__header">
      <div class="solutions-view__header-row">
        <div>
          <h2 class="solutions-view__header-title font-heading">
            Предложения банка по текущей ситуации
          </h2>
          <p class="solutions-view__header-subtitle">
            Риск анализируется backend, продукты и предварительные условия приходят из Product Catalog Mock.
          </p>
        </div>
        <button @click="activeTab = 'radar'" class="solutions-view__header-btn-back">
          ← К дашборду
        </button>
      </div>
    </div>

    <div v-if="loading" class="alfa-card p-8 text-sm text-[#5F5F66]">
      Анализируем риск и запрашиваем каталог банка…
    </div>

    <div v-else-if="error" class="alfa-card p-8 text-sm text-[#EF3124]">
      {{ error }}
    </div>

    <div v-else-if="!options.length" class="alfa-card p-8">
      <h3 class="font-heading text-sm">
        {{ recommendation?.title || 'Финансирование сейчас не требуется' }}
      </h3>
      <p class="text-xs text-[#5F5F66] mt-2">
        {{ recommendation?.nonFinancialActions?.join(' · ') || 'По текущему анализу подходящих кредитных продуктов нет.' }}
      </p>
    </div>

    <div v-else class="solutions-view__grid">
      <article
        v-for="(option, index) in options"
        :key="option.optionId"
        :class="['solutions-view__product-card', index === 0 && 'solutions-view__product-card--recommended']"
      >
        <div v-if="index === 0" class="solutions-view__product-card-badge">
          Подобрано по уровню {{ recommendation.alarmLevel }}
        </div>

        <div>
          <div class="solutions-view__product-card-meta">
            <span class="type">{{ option.productCode }}</span>
            <span class="speed">Предварительный расчёт</span>
          </div>
          <h3 class="solutions-view__product-card-title font-heading">
            {{ option.productName }}
          </h3>
          <p class="solutions-view__product-card-desc">
            {{ option.whySelected?.join(' · ') || recommendation.title }}
          </p>

          <div class="solutions-view__product-card-params">
            <div class="param-row">
              <span class="param-label">Сумма:</span>
              <span class="param-value">{{ formatMoney(option.suggestedAmount) }}</span>
            </div>
            <div class="param-row">
              <span class="param-label">Срок:</span>
              <span class="param-value">{{ option.termMonths }} мес.</span>
            </div>
            <div class="param-row">
              <span class="param-label">Предварительная ставка:</span>
              <span class="param-value">{{ option.estimatedAnnualRate }}%</span>
            </div>
            <div class="param-row">
              <span class="param-label">Платёж:</span>
              <span class="param-value">{{ formatMoney(option.estimatedMonthlyPayment) }}/мес.</span>
            </div>
          </div>
        </div>

        <div class="solutions-view__product-card-footer">
          <div class="text-center text-[10px] text-alfa-neutral-500 mb-2">
            Предложение не является решением банка
          </div>
          <button
            @click="choose(option)"
            class="btn-alfa-primary w-full"
            :disabled="Boolean(submitting)"
          >
            {{ submitting === option.optionId ? 'Создаём заявку…' : 'Перейти к заявке' }}
          </button>
        </div>
      </article>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/SolutionsView.scss"></style>
