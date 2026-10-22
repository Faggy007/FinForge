<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { toastMessage, isToastVisible } = useCabinetState()
</script>

<template>
  <div id="toast" :class="{ show: isToastVisible }" role="status">
    <div class="toast-badge">✓</div>
    <span>{{ toastMessage }}</span>
  </div>
</template>

<style lang="scss" src="@/styles/Toast.scss"></style>
