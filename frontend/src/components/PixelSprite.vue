<script setup>
import { computed } from 'vue'
import { spriteSVG } from '../sprites'

const props = defineProps({
  base: { type: String, required: true },
  rarity: { type: String, default: 'N' },
  seed: { type: Number, default: 1 },
  name: { type: String, default: '' },
  size: { type: [Number, String], default: 64 },
})

const imgSrc = computed(() => {
  const b = props.base
  const n = props.name || ''
  const r = props.rarity
  if (b === 'one_handed') {
    if (n.includes('阐释')) return '/sprites/aincrad/weapons/elucidator.png'
    if (n.includes('逐暗')) return '/sprites/aincrad/weapons/dark-repulser.png'
    if (r === 'UR') return '/sprites/aincrad/weapons/dark-repulser.png'
    if (r === 'SSR') return '/sprites/aincrad/weapons/elucidator.png'
    return '/sprites/aincrad/weapons/anneal-blade.png'
  }
  if (b === 'rapier') {
    if (n.includes('闪烁') || r === 'SR' || r === 'SSR' || r === 'UR') {
      return '/sprites/aincrad/weapons/lambent-light.png'
    }
    return '/sprites/aincrad/weapons/wind-flower-rapier.png'
  }
  if (b === 'two_handed') return '/sprites/aincrad/weapons/greatsword.png'
  if (b === 'katana') return '/sprites/aincrad/weapons/katana.png'
  if (b === 'spear') return '/sprites/aincrad/weapons/spear.png'
  if (b === 'sword_shield') return '/sprites/aincrad/weapons/sword-shield.png'
  return null
})

const svg = computed(() => (imgSrc.value ? '' : spriteSVG(props.base, props.rarity, props.seed)))
const px = computed(() => (typeof props.size === 'number' ? props.size + 'px' : props.size))
</script>

<template>
  <img v-if="imgSrc" class="sprite img" :src="imgSrc" :alt="name || base" :style="{ width: px, height: px }" />
  <div v-else class="sprite" :style="{ width: px, height: px }" v-html="svg" />
</template>

<style scoped>
.sprite {
  flex: none;
  image-rendering: pixelated;
}

.sprite.img {
  display: block;
  object-fit: contain;
}

.sprite :deep(svg) {
  display: block;
}
</style>
