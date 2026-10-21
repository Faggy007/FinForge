<script setup lang="ts">
import { useCabinetState } from '../composables/useCabinetState'

const { toastMessage, isToastVisible } = useCabinetState()
</script>

<template>
  <div id="toast" :class="{ show: isToastVisible }" role="status">
    {{ toastMessage }}
  </div>
</template>
