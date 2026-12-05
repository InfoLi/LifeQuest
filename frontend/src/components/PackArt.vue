<script setup>
import { computed } from 'vue'

const props = defineProps({
  pack: { type: Object, required: true }, // { name, colors, icon, size, kind }
  width: { type: Number, default: 120 },
  torn: { type: Number, default: 0 }, // 0..1 how far the seal is torn
})
const cofferSrc = computed(() =>
  ['gold', 'boss', 'fullclear'].includes(props.pack.kind)
    ? '/sprites/aincrad/items/golden-relic-coffer.png'
    : '/sprites/aincrad/items/black-iron-coffer.png',
)
const style = computed(() => ({
  width: props.width + 'px',
  height: Math.round(props.width * 1.45) + 'px',
  '--c1': props.pack.colors?.[0] || '#9aa7b8',
  '--c2': props.pack.colors?.[1] || '#5a6578',
  fontSize: props.width / 10 + 'px',
}))
</script>

<template>
  <div class="pack" :style="style">
    <div class="seal" :style="{ clipPath: `inset(0 0 0 ${torn * 100}%)` }" />
    <div
      v-if="torn > 0 && torn < 1"
      class="seal strip"
      :style="{ clipPath: `inset(0 ${100 - torn * 100}% 0 0)`, transform: `translateY(${-torn * 16}px) rotate(${-torn * 7}deg)`, opacity: 1 - torn * 0.5 }"
    />
    <i v-if="torn > 0 && torn < 1" class="rip" :style="{ left: torn * 100 + '%' }" />
    <div class="foil">
      <div class="shine" />
      <div class="glare" />
      <div class="emblem"><img :src="cofferSrc" :alt="pack.name" class="coffer-img" /></div>
      <div class="name">{{ pack.name }}</div>
      <div class="cnt">{{ pack.size }} 件装备</div>
      <div class="brand">LIFE QUEST</div>
    </div>
  </div>
</template>

<style scoped>
.pack {
  position: relative;
  flex: none;
  filter: drop-shadow(0 8px 14px rgba(34, 29, 51, 0.28));
}

.foil {
  position: absolute;
  inset: 9% 0 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.35em;
  border: 2.5px solid var(--ink);
  border-radius: 0.6em 0.6em 0.9em 0.9em;
  background:
    repeating-linear-gradient(135deg, rgba(255, 255, 255, 0.08) 0 6px, transparent 6px 12px),
    linear-gradient(165deg, var(--c1), var(--c2));
  color: #fff;
  text-align: center;
  -webkit-mask: conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) 50% / 0.9em 100%;
  mask: conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) 50% / 0.9em 100%;
}

.seal {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  height: 11%;
  border: 2.5px solid var(--ink);
  border-radius: 0.5em 0.5em 0 0;
  background: repeating-linear-gradient(90deg, var(--c2) 0 0.45em, var(--c1) 0.45em 0.9em);
  transition: clip-path 0.1s;
}

.strip {
  transform-origin: 0 100%;
  transition: none;
}

.rip {
  position: absolute;
  top: 5.5%;
  width: 14px;
  height: 14px;
  margin: -7px 0 0 -7px;
  border-radius: 50%;
  background: radial-gradient(circle, #fff 0%, #fff6d8 35%, rgba(255, 220, 140, 0) 70%);
  box-shadow: 0 0 16px 6px rgba(255, 230, 170, 0.85);
  pointer-events: none;
}

/* glare that follows a tilting parent (it sets --gx/--gy and --glare: 1) */
.glare {
  position: absolute;
  inset: 0;
  background: radial-gradient(farthest-corner circle at var(--gx, 50%) var(--gy, 40%), rgba(255, 255, 255, 0.5) 0%, rgba(255, 255, 255, 0.12) 30%, rgba(255, 255, 255, 0) 62%);
  mix-blend-mode: soft-light;
  opacity: var(--glare, 0);
  pointer-events: none;
}

.shine {
  position: absolute;
  inset: -20% -60%;
  background: linear-gradient(105deg, transparent 40%, rgba(255, 255, 255, 0.45) 50%, transparent 60%);
  animation: shine 3.2s ease-in-out infinite;
}

@keyframes shine {
  0%,
  55% {
    transform: translateX(-60%);
  }
  100% {
    transform: translateX(60%);
  }
}

.emblem {
  position: relative;
  width: 3em;
  height: 3em;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  border: 2px solid rgba(255, 255, 255, 0.85);
  background: rgba(0, 0, 0, 0.16);
}

.coffer-img {
  width: 78%;
  height: 78%;
  object-fit: contain;
  image-rendering: pixelated;
}

.name {
  position: relative;
  padding: 0 0.4em;
  font-size: 1.32em;
  font-weight: 900;
  line-height: 1.2;
  letter-spacing: 0.08em;
  text-shadow: 0 2px 0 rgba(0, 0, 0, 0.22);
}

.cnt {
  position: relative;
  padding: 0.1em 0.7em;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.22);
  font-size: 0.95em;
  font-weight: 800;
}

.brand {
  position: absolute;
  bottom: 1.1em;
  font-size: 0.62em;
  font-weight: 900;
  letter-spacing: 0.25em;
  opacity: 0.75;
}
</style>
