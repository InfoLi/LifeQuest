<script setup>
import { RARITY } from '../constants'

defineProps({
  rarity: { type: String, required: true },
  size: { type: String, default: 'md' },
})
</script>

<template>
  <span class="rtag" :class="size" :style="{ background: RARITY[rarity]?.bg }">{{ rarity }}</span>
</template>

<style scoped>
.rtag {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  color: #fff;
  font-weight: 900;
  letter-spacing: 0.02em;
  border-radius: 6px;
  box-shadow: inset 0 -2px 0 rgba(0, 0, 0, 0.18);
  text-shadow: 0 1px 0 rgba(0, 0, 0, 0.15);
}

.md {
  height: 24px;
  min-width: 34px;
  padding: 0 7px;
  font-size: 14px;
}

.sm {
  height: 18px;
  min-width: 26px;
  padding: 0 5px;
  font-size: 11px;
  border-radius: 5px;
}

.lg {
  height: 30px;
  min-width: 44px;
  padding: 0 9px;
  font-size: 17px;
  border-radius: 7px;
}
</style>
