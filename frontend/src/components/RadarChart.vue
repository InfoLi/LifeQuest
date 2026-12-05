<script setup>
import { computed } from 'vue'
import { ATTRS } from '../constants'

const props = defineProps({
  values: { type: Object, required: true },
  size: { type: Number, default: 240 },
})

const KEYS = ['STR', 'AGI', 'INT', 'VIT', 'SPR']
const c = computed(() => props.size / 2)
const r = computed(() => props.size / 2 - 38)
const top = computed(() => Math.max(10, ...KEYS.map((k) => props.values[k] || 0)))

function point(i, ratio) {
  const angle = -Math.PI / 2 + (i * 2 * Math.PI) / KEYS.length
  return [c.value + Math.cos(angle) * r.value * ratio, c.value + Math.sin(angle) * r.value * ratio]
}

const rings = computed(() => [0.25, 0.5, 0.75, 1].map((ratio) => KEYS.map((_, i) => point(i, ratio).join(',')).join(' ')))
const shape = computed(() => KEYS.map((k, i) => point(i, Math.max(0.04, (props.values[k] || 0) / top.value)).join(',')).join(' '))
const labels = computed(() =>
  KEYS.map((k, i) => {
    const [x, y] = point(i, 1.24)
    return { k, x, y, name: ATTRS[k].name, color: ATTRS[k].color, value: props.values[k] || 0 }
  }),
)
</script>

<template>
  <svg :width="size" :height="size" :viewBox="`0 0 ${size} ${size}`" class="radar">
    <polygon v-for="(ring, i) in rings" :key="i" :points="ring" class="ring" />
    <line v-for="(_, i) in KEYS" :key="'l' + i" :x1="c" :y1="c" :x2="point(i, 1)[0]" :y2="point(i, 1)[1]" class="axis" />
    <polygon :points="shape" class="shape" />
    <g v-for="l in labels" :key="l.k">
      <text :x="l.x" :y="l.y - 4" text-anchor="middle" class="label" :fill="l.color">{{ l.name }}</text>
      <text :x="l.x" :y="l.y + 11" text-anchor="middle" class="value">{{ l.value }}</text>
    </g>
  </svg>
</template>

<style scoped>
.radar {
  display: block;
  margin: 0 auto;
  overflow: visible;
}

.ring {
  fill: none;
  stroke: #ddd3c1;
  stroke-dasharray: 3 3;
}

.ring:last-of-type {
  stroke-dasharray: none;
}

.axis {
  stroke: #e4dccd;
}

.shape {
  fill: rgba(200, 150, 62, 0.22);
  stroke: var(--gold);
  stroke-width: 2.5;
  stroke-linejoin: round;
  transition: all 0.6s;
}

.label {
  font-size: 12px;
  font-weight: 900;
}

.value {
  font-size: 11px;
  font-weight: 700;
  fill: var(--muted);
  font-variant-numeric: tabular-nums;
}
</style>
