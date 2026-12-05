<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { reducedMotion } from '../motion'

// A number that rolls to its new value (and gives a little bump when it goes up).
const props = defineProps({
  value: { type: Number, default: 0 },
  format: { type: Function, default: null },
  duration: { type: Number, default: 800 },
})

const shown = ref(props.value)
const el = ref(null)
let raf = 0

watch(
  () => props.value,
  (to, from) => {
    cancelAnimationFrame(raf)
    if (from == null || to === from || reducedMotion() || document.hidden) {
      shown.value = to
      return
    }
    const a = shown.value
    const start = performance.now()
    const step = (now) => {
      const t = Math.min(1, (now - start) / props.duration)
      shown.value = Math.round(a + (to - a) * (1 - (1 - t) ** 3))
      if (t < 1) raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    if (to > from && el.value?.animate) {
      el.value.animate([{ transform: 'scale(1)' }, { transform: 'scale(1.22)', offset: 0.3 }, { transform: 'scale(1)' }], {
        duration: 520,
        easing: 'cubic-bezier(0.34, 1.56, 0.64, 1)',
      })
    }
  },
)

onBeforeUnmount(() => cancelAnimationFrame(raf))
</script>

<template>
  <span ref="el" class="countup num">{{ format ? format(shown) : shown }}</span>
</template>

<style scoped>
.countup {
  display: inline-block;
}
</style>
