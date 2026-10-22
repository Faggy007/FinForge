<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { isOverdraftActive, showExpressModal } = useCabinetState()
</script>

<template>
  <div class="liquidity-levels">
    <div class="liquidity-levels__header">
      <h3 class="title">
        Уровни ликвидности
      </h3>
      <span class="meta">Мониторинг риска</span>
    </div>

    <div class="liquidity-levels__stack">
      <div
        :class="[
          'liquidity-levels__item',
          isOverdraftActive && 'liquidity-levels__item--active-overdraft'
        ]"
      >
        <div class="item-top">
          <div class="item-title">
            <span class="roman">I.</span>
            <strong>Уже долг</strong>
          </div>
          <span class="badge">
            {{ isOverdraftActive ? 'Активен (860к ₽)' : '0 ₽' }}
          </span>
        </div>
        <p class="item-desc">
          {{ isOverdraftActive ? 'Лимит овердрафта используется. Автопогашение с выручки.' : 'Овердрафт закрыт. Задолженности перед банком нет.' }}
        </p>
      </div>

      <div
        :class="[
          'liquidity-levels__item',
          !isOverdraftActive ? 'liquidity-levels__item--danger' : 'liquidity-levels__item--resolved'
        ]"
      >
        <div class="item-top">
          <div class="item-title">
            <span class="roman">II.</span>
            <strong>100% минус</strong>
          </div>
          <span class="badge">
            {{ !isOverdraftActive ? 'Активен' : 'Ликвидирован' }}
          </span>
        </div>
        <p class="item-desc">
          <template v-if="!isOverdraftActive">
            03 ноября прогнозируется кассовый разрыв <strong class="text-[#EF3124] font-num">-860 000 ₽</strong>. Требуется финансирование.
          </template>
          <template v-else>
            Разрыв 03 ноября закрыт лимитом овердрафта.
          </template>
        </p>
        <button
          v-if="!isOverdraftActive"
          @click="showExpressModal = true"
          class="btn-resolve"
        >
          Ликвидировать разрыв
        </button>
      </div>

      <div class="liquidity-levels__item">
        <div class="item-top">
          <div class="item-title">
            <span class="roman">III.</span>
            <strong>Зона риска</strong>
          </div>
          <span class="badge">Буфер 300к ₽</span>
        </div>
        <p class="item-desc">
          Контроль снижения остатка ниже резервного минимума компании.
        </p>
      </div>

      <div class="liquidity-levels__item">
        <div class="item-top">
          <div class="item-title">
            <span class="roman">IV.</span>
            <strong>ОК</strong>
          </div>
          <span class="badge">Норма</span>
        </div>
        <p class="item-desc">
          Финансовая устойчивость высокая, платежи обеспечены.
        </p>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/LiquidityLevels.scss"></style>
