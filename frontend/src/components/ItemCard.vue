<script setup>
import { computed } from 'vue'
import { RARITY, SHOWCASE, fmtDate } from '../constants'
import PixelSprite from './PixelSprite.vue'
import RarityTag from './RarityTag.vue'

const props = defineProps({
  item: { type: Object, required: true },
  tilt: { type: Boolean, default: false },
})
const r = computed(() => RARITY[props.item.rarity])
const frame = computed(() => {
  const k = props.item.rarity
  if (k === 'UR') return 'linear-gradient(135deg,#ff7ab6,#9a6bff 40%,#4fc3ff 70%,#ffd36b)'
  if (k === 'SSR') return 'linear-gradient(160deg,#ffe39a,#e0aa45 45%,#b37a22)'
  if (k === 'SR') return 'linear-gradient(160deg,#a58cff,#7b5ce6 40%,#5a3fc0)'
  if (k === 'R') return 'linear-gradient(160deg,#8db8f5,#4a82db 45%,#3360b5)'
  return 'linear-gradient(160deg,#c9ced8,#9aa0ad)'
})
const origin = computed(() => {
  const o = props.item.origin || {}
  return [o.day && fmtDate(o.day), o.floor && `第 ${o.floor} 层`, o.pack].filter(Boolean).join(' · ')
})
const SPECIAL_ICONS = {
  guard: '/sprites/aincrad/items/teleport-crystal.png',
  feather: '/sprites/aincrad/items/healing-crystal.png',
}
const kind = computed(() => [props.item.slot_name, props.item.base_name].filter(Boolean).join(' · '))
</script>

<template>
  <div class="icard" :class="[`r-${item.rarity}`, { tilt }]" :style="{ background: frame, '--glow': r.glow }">
    <div class="show" :style="{ background: SHOWCASE[item.rarity] }">
      <i class="star" style="left: 9%; top: 14%" /><i class="star" style="left: 82%; top: 20%" />
      <i class="star s" style="left: 70%; top: 52%" /><i class="star s" style="left: 20%; top: 58%" />
      <div class="halo" />
      <div class="ped" />
      <PixelSprite class="spr" :base="item.base" :rarity="item.rarity" :seed="item.seed" :name="item.name" :size="136" />
      <div class="no">NO. {{ item.serial }}</div>
      <div v-if="item.equipped" class="eq">佩戴中</div>
    </div>
    <div class="body linen">
      <div class="head">
        <RarityTag :rarity="item.rarity" size="lg" />
        <div class="nm">{{ item.name }}</div>
        <div class="score num" :class="`rt-${item.rarity}`">{{ item.score }}</div>
      </div>
      <div class="meta">{{ origin }}</div>
      <div class="stats">
        <div><small>主属性</small><b>{{ item.main.label }}</b></div>
        <div><small>类别</small><b>{{ kind }}</b></div>
        <div><small>拆解</small><b>{{ item.salvage }} 柯尔</b></div>
      </div>
      <div class="affixes">
        <div v-for="(a, i) in item.affixes" :key="i" class="af" :style="{ background: RARITY[a.rarity].bg }">
          <img v-if="SPECIAL_ICONS[a.key]" :src="SPECIAL_ICONS[a.key]" :alt="a.label" class="sp-ic" />
          <span class="ar">{{ a.rarity }}</span>
          <span class="al">{{ a.label }}</span>
          <em v-if="a.desc">{{ a.desc }}</em>
        </div>
      </div>
      <blockquote v-if="item.origin?.lore" class="lore">「{{ item.origin.lore }}」</blockquote>
    </div>
  </div>
</template>

<style scoped>
.icard {
  position: relative;
  padding: 7px;
  border-radius: 20px;
  box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.55), 0 18px 36px rgba(34, 29, 51, 0.25), 0 0 46px var(--glow);
}

.tilt {
  transform: rotate(-1.2deg);
}

.show {
  position: relative;
  height: 200px;
  border: 2.5px solid var(--ink);
  border-radius: 14px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}

.halo {
  position: absolute;
  width: 190px;
  height: 190px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255, 236, 170, 0.55), rgba(255, 236, 170, 0) 66%);
}

.r-N .halo {
  background: radial-gradient(circle, rgba(255, 255, 255, 0.35), rgba(255, 255, 255, 0) 66%);
}

.ped {
  position: absolute;
  bottom: 18px;
  width: 124px;
  height: 20px;
  border: 2.5px solid var(--ink);
  border-radius: 3px;
  background: rgba(255, 255, 255, 0.35);
  box-shadow: inset 0 -6px 0 rgba(0, 0, 0, 0.18);
}

.spr {
  position: relative;
  margin-bottom: 18px;
  filter: drop-shadow(0 0 10px rgba(255, 240, 200, 0.55));
}

.star {
  position: absolute;
  width: 4px;
  height: 4px;
  background: #fff;
  opacity: 0.9;
}

.star.s {
  width: 3px;
  height: 3px;
}

.no {
  position: absolute;
  left: 11px;
  bottom: 7px;
  color: #fff;
  font-size: 11px;
  font-weight: 900;
  letter-spacing: 0.22em;
  text-shadow: 0 1px 0 #000;
}

.eq {
  position: absolute;
  right: 9px;
  top: 9px;
  padding: 2px 9px;
  border-radius: 999px;
  background: var(--ink);
  color: var(--gold-2);
  font-size: 11px;
  font-weight: 900;
  letter-spacing: 0.14em;
}

.body {
  margin-top: 6px;
  padding: 12px 14px 14px;
  border: 2.5px solid var(--ink);
  border-radius: 14px;
}

.head {
  display: flex;
  align-items: flex-start;
  gap: 9px;
}

.head :deep(.rtag) {
  margin-top: 2px;
}

.nm {
  flex: 1;
  min-width: 0;
  font-size: 21px;
  font-weight: 900;
  line-height: 1.3;
}

.score {
  font-size: 34px;
  font-weight: 900;
  line-height: 1;
  border-bottom: 2px dotted #c9c0b0;
}

.meta {
  margin: 6px 0 10px;
  font-size: 12px;
  color: var(--muted);
}

.stats {
  display: grid;
  grid-template-columns: 1.2fr 1.1fr 0.8fr;
  border-top: 1.5px solid #e0d8c8;
  border-bottom: 1.5px solid #e0d8c8;
}

.stats div {
  padding: 7px 4px;
  text-align: center;
  min-width: 0;
}

.stats div + div {
  border-left: 1.5px solid #e0d8c8;
}

.stats small {
  display: block;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.2em;
  color: var(--muted);
}

.stats b {
  display: block;
  font-size: 13.5px;
  font-weight: 900;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.affixes {
  display: grid;
  gap: 6px;
  margin-top: 10px;
}

.af {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 34px;
  padding: 5px 10px;
  border-radius: 9px;
  color: #fff;
  font-size: 13.5px;
  font-weight: 800;
  box-shadow: inset 0 -2px 0 rgba(0, 0, 0, 0.12);
}

.ar {
  flex: none;
  min-width: 30px;
  padding: 1px 5px;
  border-radius: 5px;
  background: rgba(0, 0, 0, 0.2);
  font-size: 10.5px;
  text-align: center;
}

.sp-ic {
  flex: none;
  width: 20px;
  height: 20px;
  object-fit: contain;
  image-rendering: pixelated;
}

.al {
  white-space: nowrap;
}

.af em {
  margin-left: auto;
  font-style: normal;
  font-weight: 600;
  font-size: 11.5px;
  opacity: 0.95;
  text-align: right;
}

.lore {
  margin: 10px 0 0;
  padding: 8px 10px;
  border-radius: 10px;
  border-left: 3px solid var(--gold);
  background: var(--gold-soft);
  font-size: 12px;
  font-weight: 700;
  line-height: 1.55;
  color: #6b4b12;
}
</style>
