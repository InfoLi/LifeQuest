<script setup>
import { RARITY, SHOWCASE } from '../constants'
import Icon from './Icon.vue'
import PixelSprite from './PixelSprite.vue'
import RarityTag from './RarityTag.vue'

defineProps({
  item: { type: Object, required: true },
  selected: { type: Boolean, default: false },
  selectable: { type: Boolean, default: false },
})
</script>

<template>
  <button class="tile" :class="{ selected, dim: selectable && !selected }" :style="{ '--rc': RARITY[item.rarity].color }">
    <div class="art" :style="{ background: SHOWCASE[item.rarity] }">
      <PixelSprite :base="item.base" :rarity="item.rarity" :seed="item.seed" :name="item.name" size="78%" />
      <RarityTag class="rt" :rarity="item.rarity" size="sm" />
      <span v-if="item.favorite" class="fav"><Icon name="heart" :size="12" :stroke="2.4" /></span>
      <span v-if="item.equipped" class="eq">E</span>
      <span v-if="selectable" class="sel"><Icon v-if="selected" name="check" :size="14" :stroke="3" /></span>
    </div>
    <div class="info">
      <span class="nm">{{ item.name }}</span>
      <b class="num" :class="`rt-${item.rarity}`">{{ item.score }}</b>
    </div>
  </button>
</template>

<style scoped>
.tile {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: 4px;
  border: none;
  border-radius: 14px;
  background: var(--card);
  box-shadow: 0 0 0 2px var(--rc), 0 4px 10px rgba(80, 60, 30, 0.08);
  text-align: left;
  transition: transform 0.1s, opacity 0.2s;
}

.tile:active {
  transform: scale(0.96);
}

.dim {
  opacity: 0.6;
}

.selected {
  box-shadow: 0 0 0 3px var(--ink), 0 4px 10px rgba(80, 60, 30, 0.08);
}

.art {
  position: relative;
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2px solid var(--ink);
  border-radius: 10px;
  overflow: hidden;
}

.rt {
  position: absolute;
  left: 4px;
  top: 4px;
}

.fav {
  position: absolute;
  right: 4px;
  top: 4px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  color: var(--red);
}

.eq {
  position: absolute;
  right: 4px;
  bottom: 4px;
  width: 20px;
  height: 20px;
  border-radius: 6px;
  background: var(--ink);
  color: var(--gold-2);
  font-size: 11px;
  font-weight: 900;
  display: flex;
  align-items: center;
  justify-content: center;
}

.sel {
  position: absolute;
  right: 4px;
  top: 4px;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 2px solid #fff;
  background: rgba(34, 29, 51, 0.35);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
}

.selected .sel {
  background: var(--ink);
}

.info {
  display: flex;
  align-items: baseline;
  gap: 4px;
  padding: 5px 3px 2px;
}

.nm {
  flex: 1;
  min-width: 0;
  font-size: 11.5px;
  font-weight: 800;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.info b {
  font-size: 13px;
  font-weight: 900;
}
</style>
