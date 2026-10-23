<script setup lang="ts">
defineProps<{
  text: string
}>()
</script>

<template>
  <span class="info-tooltip" tabindex="0">
    <span class="info-tooltip__trigger">?</span>
    <span class="info-tooltip__popover" role="tooltip">{{ text }}</span>
  </span>
</template>

<style lang="scss" scoped>
.info-tooltip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  position: relative;
  vertical-align: middle;
  margin-left: 5px;
  cursor: help;
  outline: none;

  &__trigger {
    width: 15px;
    height: 15px;
    border-radius: 50%;
    font-size: 10px;
    font-weight: 700;
    line-height: 1;
    font-family: 'Styrene UI', sans-serif;
    background-color: #EDEEF0;
    color: #5F5F66;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: background-color 0.15s ease, color 0.15s ease, transform 0.15s ease;
  }

  &:hover &__trigger,
  &:focus-visible &__trigger {
    background-color: #212124;
    color: #FFFFFF;
    transform: scale(1.05);
  }

  &__popover {
    position: absolute;
    bottom: calc(100% + 8px);
    left: 50%;
    transform: translateX(-50%) translateY(4px);
    background-color: #212124;
    color: #FFFFFF;
    font-size: 11.5px;
    line-height: 15px;
    font-weight: 400;
    font-family: 'Styrene UI', sans-serif;
    padding: 7px 11px;
    border-radius: 8px;
    white-space: normal;
    width: max-content;
    max-width: 250px;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.18);
    pointer-events: none;
    opacity: 0;
    visibility: hidden;
    transition: opacity 0.15s ease, transform 0.15s ease, visibility 0.15s ease;
    z-index: 999;
    text-align: left;

    &::after {
      content: '';
      position: absolute;
      top: 100%;
      left: 50%;
      transform: translateX(-50%);
      border-width: 5px;
      border-style: solid;
      border-color: #212124 transparent transparent transparent;
    }
  }

  &:hover &__popover,
  &:focus-visible &__popover {
    opacity: 1;
    visibility: visible;
    transform: translateX(-50%) translateY(0);
  }
}
</style>
