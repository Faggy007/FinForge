<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { toastMessage, isToastVisible } = useCabinetState()
</script>

<template>
  <div id="toast" :class="{ show: isToastVisible }" role="status">
    <div class="toast-badge">
      <svg class="w-3.5 h-3.5 text-white" viewBox="0 0 16 16" fill="currentColor">
        <path fill-rule="evenodd" clip-rule="evenodd" d="M12.207 4.793a1 1 0 010 1.414l-5 5a1 1 0 01-1.414 0l-2.5-2.5a1 1 0 011.414-1.414L6.5 9.086l4.293-4.293a1 1 0 011.414 0z" />
      </svg>
    </div>
    <span>{{ toastMessage }}</span>
  </div>
</template>

<style lang="scss" src="@/styles/Toast.scss"></style>
