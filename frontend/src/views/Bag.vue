<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import { RARITY, RARITY_ORDER, SHOWCASE, SLOTS } from '../constants'
import { sfx } from '../sfx'
import { pushEffects, setPlayer, toast } from '../store'
import Icon from '../components/Icon.vue'
import ItemCard from '../components/ItemCard.vue'
import ItemTile from '../components/ItemTile.vue'
import PixelSprite from '../components/PixelSprite.vue'
import RarityTag from '../components/RarityTag.vue'
import Sheet from '../components/Sheet.vue'

const inv = ref(null)
const busy = ref(false)
const slot = ref('all')
const rarity = ref(null)
const favOnly = ref(false)
const sort = ref('rarity')
const openId = ref(null)
const salvaging = ref(false)
const picked = ref(new Set())
const confirming = ref(false)
watch(picked, () => (confirming.value = false))

async function load() {
  try {
    inv.value = await api('GET', '/api/inventory')
  } catch (e) {
    toast(e.message, 'error')
  }
}
onMounted(load)

const SLOT_TABS = [
  { key: 'all', name: '全部' },
  { key: 'weapon', name: '武器' },
  { key: 'armor', name: '防具' },
  { key: 'accessory', name: '饰品' },
]

const shown = computed(() => {
  let list = inv.value?.items || []
  if (slot.value !== 'all') list = list.filter((i) => i.slot === slot.value)
  if (rarity.value) list = list.filter((i) => i.rarity === rarity.value)
  if (favOnly.value) list = list.filter((i) => i.favorite)
  const r = (i) => RARITY_ORDER.indexOf(i.rarity)
  const by = {
    rarity: (a, b) => r(b) - r(a) || b.score - a.score,
    score: (a, b) => b.score - a.score,
    new: (a, b) => b.id - a.id,
  }[sort.value]
  return [...list].sort(by)
})

const item = computed(() => inv.value?.items.find((i) => i.id === openId.value) || null)
const equippedSame = computed(() => {
  if (!item.value || !inv.value) return []
  const keys = item.value.slot === 'accessory' ? ['acc1', 'acc2'] : [item.value.slot]
  return keys.map((k) => ({ key: k, item: inv.value.equipped[k] }))
})
const accFull = computed(() => item.value?.slot === 'accessory' && equippedSame.value.every((e) => e.item))

function apply(res) {
  const { player, effects, coins, ...rest } = res
  inv.value = rest
  setPlayer(player)
  pushEffects(effects)
  return coins
}

async function run(fn) {
  busy.value = true
  try {
    await fn()
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}

const equip = (slotKey = null) =>
  run(async () => {
    apply(await api('POST', `/api/items/${item.value.id}/equip`, { slot: slotKey }))
    sfx.equip()
    toast('已佩戴')
  })
const unequip = () =>
  run(async () => {
    apply(await api('POST', `/api/items/${item.value.id}/unequip`))
    toast('已卸下')
  })
const toggleFav = () =>
  run(async () => {
    const updated = await api('POST', `/api/items/${item.value.id}/favorite`, { favorite: !item.value.favorite })
    Object.assign(item.value, updated)
  })
const salvageOne = () =>
  run(async () => {
    const coins = apply(await api('POST', '/api/items/salvage', { ids: [item.value.id] }))
    sfx.salvage()
    openId.value = null
    toast(`拆解完成，回收 ${coins} 柯尔`)
  })

function tap(it) {
  if (!salvaging.value) return (openId.value = it.id)
  if (it.equipped || it.favorite) return toast('佩戴中或已锁定的装备无法拆解', 'error')
  const s = new Set(picked.value)
  s.has(it.id) ? s.delete(it.id) : s.add(it.id)
  picked.value = s
}

function pickLow() {
  picked.value = new Set(
    (inv.value?.items || []).filter((i) => ['N', 'R'].includes(i.rarity) && !i.equipped && !i.favorite).map((i) => i.id),
  )
}

const pickedCoins = computed(() =>
  (inv.value?.items || []).filter((i) => picked.value.has(i.id)).reduce((n, i) => n + i.salvage, 0),
)

const salvageMany = () => {
  if (!confirming.value) {
    confirming.value = true
    return
  }
  return run(async () => {
    const coins = apply(await api('POST', '/api/items/salvage', { ids: [...picked.value] }))
    sfx.salvage()
    toast(`拆解 ${picked.value.size} 件装备，回收 ${coins} 柯尔`)
    picked.value = new Set()
    salvaging.value = false
  })
}

function openSlot(key) {
  const it = inv.value?.equipped[key]
  if (it) openId.value = it.id
  else slot.value = key.startsWith('acc') ? 'accessory' : key
}
</script>

<template>
  <div class="page">
    <header class="page-head">
      <div>
        <div class="sub">INVENTORY</div>
        <h1>武装行囊</h1>
      </div>
      <span class="spacer" />
      <span class="chip">{{ inv?.items.length ?? 0 }} 件</span>
    </header>

    <template v-if="inv">
      <!-- equipped -->
      <section class="mat">
        <div class="equip linen ink-frame">
          <div class="slots">
            <button v-for="(s, key) in SLOTS" :key="key" class="eslot" @click="openSlot(key)">
              <div
                class="box"
                :style="inv.equipped[key] ? { background: SHOWCASE[inv.equipped[key].rarity], boxShadow: `0 0 0 2px ${RARITY[inv.equipped[key].rarity].color}` } : {}"
              >
                <PixelSprite
                  v-if="inv.equipped[key]"
                  :base="inv.equipped[key].base"
                  :rarity="inv.equipped[key].rarity"
                  :seed="inv.equipped[key].seed"
                  :name="inv.equipped[key].name"
                  size="80%"
                />
                <Icon v-else :name="s.icon" :size="24" :stroke="1.5" />
                <RarityTag v-if="inv.equipped[key]" class="rt" :rarity="inv.equipped[key].rarity" size="sm" />
              </div>
              <span>{{ s.name }}</span>
            </button>
          </div>
          <div class="bonus">
            <div class="bt">武装共鸣</div>
            <div v-if="inv.bonuses.length" class="chips">
              <span v-for="b in inv.bonuses" :key="b.key" class="chip small" :class="{ gold: b.desc }" :title="b.desc">
                {{ b.label }}<template v-if="b.capped">（满额）</template>
              </span>
            </div>
            <div v-else class="muted small">暂无佩戴中的武装</div>
          </div>
        </div>
      </section>

      <!-- filters -->
      <div class="tabs filters">
        <button v-for="t in SLOT_TABS" :key="t.key" :class="{ on: slot === t.key }" @click="slot = t.key">{{ t.name }}</button>
      </div>
      <div class="frow">
        <button class="rf" :class="{ on: !rarity }" @click="rarity = null">全部</button>
        <button
          v-for="r in RARITY_ORDER"
          :key="r"
          class="rf"
          :class="{ on: rarity === r }"
          :style="rarity === r ? { background: RARITY[r].bg, color: '#fff', borderColor: 'transparent' } : { color: RARITY[r].color }"
          @click="rarity = rarity === r ? null : r"
        >
          {{ r }}<small class="num">{{ inv.counts[r] || 0 }}</small>
        </button>
        <button class="rf fav" :class="{ on: favOnly }" @click="favOnly = !favOnly"><Icon name="heart" :size="14" :stroke="2.4" /></button>
      </div>
      <div class="frow tools">
        <select v-model="sort" class="sort">
          <option value="rarity">按品质</option>
          <option value="score">按评分</option>
          <option value="new">按入手顺序</option>
        </select>
        <span class="spacer" />
        <button v-if="!salvaging" class="btn small ghost" @click="salvaging = true"><Icon name="hammer" :size="15" />批量拆解</button>
        <template v-else>
          <button class="btn small ghost" @click="pickLow">全选 N / R</button>
          <button class="btn small ghost" @click="(salvaging = false), (picked = new Set())">取消</button>
        </template>
      </div>

      <div v-if="salvaging" class="smithy-banner">
        <img src="/sprites/aincrad/scenes/lindarth-smithy.webp" alt="琳达司锻冶屋" class="smithy-bg" />
        <div class="smithy-scrim" />
        <img src="/sprites/aincrad/lisbeth.png" alt="莉兹贝特" class="smithy-npc" />
        <div class="smithy-txt">
          <b>琳达司锻冶屋 · 装备拆解</b>
          <span>选定武装后回收柯尔</span>
        </div>
      </div>

      <div v-if="shown.length" class="grid stagger">
        <ItemTile v-for="it in shown" :key="it.id" :item="it" :selectable="salvaging" :selected="picked.has(it.id)" @click="tap(it)" />
      </div>
      <div v-else class="card empty">
        {{ inv.items.length ? '无匹配的武装' : '行囊内尚无武装' }}
        <div v-if="!inv.items.length" style="margin-top: 12px"><RouterLink to="/supply" class="btn small">前往秘匣</RouterLink></div>
      </div>

      <Transition name="fade">
        <div v-if="salvaging && picked.size" class="salvage-bar dark-bar">
          <span>已选 <b class="num">{{ picked.size }}</b> 件，回收 <b class="num gold">{{ pickedCoins }}</b> 柯尔</span>
          <button class="btn small" :class="confirming ? 'danger-solid' : 'gold'" :disabled="busy" @click="salvageMany">{{ confirming ? '确认拆解' : '拆 解' }}</button>
        </div>
      </Transition>
    </template>
    <div v-else class="empty">加载中…</div>

    <Sheet :open="!!item" plain @close="openId = null">
      <template v-if="item">
        <ItemCard :item="item" />
        <div v-if="!item.equipped && equippedSame.some((e) => e.item)" class="compare">
          <div v-for="e in equippedSame.filter((x) => x.item)" :key="e.key">
            当前{{ SLOTS[e.key].name }}：<b :class="`rt-${e.item.rarity}`">{{ e.item.rarity }}</b> {{ e.item.name }}（评分 {{ e.item.score }}）
          </div>
        </div>
        <div class="acts">
          <button class="icon-btn fav" :class="{ on: item.favorite }" :disabled="busy" aria-label="锁定" @click="toggleFav">
            <Icon name="heart" :size="20" :stroke="2.2" />
          </button>
          <template v-if="item.equipped">
            <button class="btn ghost" :disabled="busy" @click="unequip">卸 下</button>
          </template>
          <template v-else-if="accFull">
            <button class="btn" :disabled="busy" @click="equip('acc1')">替换饰品 Ⅰ</button>
            <button class="btn" :disabled="busy" @click="equip('acc2')">替换饰品 Ⅱ</button>
          </template>
          <button v-else class="btn" :disabled="busy" @click="equip()">佩 戴</button>
          <button v-if="!item.equipped && !item.favorite" class="btn danger" :disabled="busy" @click="salvageOne">
            拆解 +{{ item.salvage }}
          </button>
        </div>
      </template>
    </Sheet>
  </div>
</template>

<style scoped>
.equip {
  padding: 14px;
}

.slots {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
}

.eslot {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  padding: 0;
  border: none;
  background: none;
  font-size: 11.5px;
  font-weight: 800;
  color: var(--muted);
}

.box {
  position: relative;
  width: 100%;
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2.5px solid var(--ink);
  border-radius: 14px;
  background: repeating-linear-gradient(45deg, #efe7d7 0 6px, #e7ddca 6px 12px);
  color: #b9ad97;
}

.box .rt {
  position: absolute;
  left: 3px;
  top: 3px;
}

.bonus {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1.5px dashed var(--line-strong);
}

.bt {
  margin-bottom: 7px;
  font-size: 11px;
  font-weight: 900;
  letter-spacing: 0.3em;
  color: var(--muted);
}

.small {
  font-size: 13px;
}

.filters {
  margin-top: 18px;
}

.frow {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
  overflow-x: auto;
}

.rf {
  flex: none;
  height: 32px;
  padding: 0 10px;
  border-radius: 999px;
  border: 1.5px solid var(--line);
  background: #fff;
  font-size: 13px;
  font-weight: 900;
  color: var(--ink);
}

.rf small {
  margin-left: 4px;
  font-size: 11px;
  opacity: 0.7;
}

.rf.on {
  background: var(--ink);
  color: #fff;
  border-color: var(--ink);
}

.rf.fav {
  color: var(--red);
}

.rf.fav.on {
  background: var(--red);
  border-color: var(--red);
  color: #fff;
}

.tools {
  margin-bottom: 14px;
}

.smithy-banner {
  position: relative;
  height: 76px;
  margin-bottom: 14px;
  border-radius: 14px;
  border: 2px solid var(--ink);
  overflow: hidden;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 12px;
}

.smithy-bg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  image-rendering: pixelated;
}

.smithy-scrim {
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, rgba(24, 18, 34, 0.82), rgba(24, 18, 34, 0.45));
}

.smithy-npc {
  position: relative;
  z-index: 2;
  width: 58px;
  height: 58px;
  object-fit: contain;
  image-rendering: pixelated;
}

.smithy-txt {
  position: relative;
  z-index: 2;
  color: #fff;
  text-shadow: 0 1px 3px rgba(0, 0, 0, 0.7);
}

.smithy-txt b {
  display: block;
  font-size: 14px;
  font-weight: 900;
}

.smithy-txt span {
  font-size: 11.5px;
  color: #e4dcf0;
}

.sort {
  height: 34px;
  padding: 0 10px;
  border-radius: 10px;
  border: 1.5px solid var(--line);
  background: #fff;
  font-size: 13px;
  font-weight: 700;
}

.grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.danger-solid {
  background: var(--red);
  color: #fff;
}

.salvage-bar {
  position: fixed;
  left: 50%;
  transform: translateX(-50%);
  bottom: calc(var(--safe-bottom) + 86px);
  z-index: 41;
  width: min(calc(100% - 28px), 520px);
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 10px 10px 18px;
  font-size: 14px;
}

.salvage-bar span {
  flex: 1;
}

.gold {
  color: var(--gold-2);
}

.compare {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 12px;
  background: #fff;
  border: 1.5px dashed var(--line-strong);
  font-size: 13px;
  color: var(--muted);
}

.compare b {
  font-weight: 900;
}

.acts {
  display: flex;
  gap: 8px;
  margin-top: 14px;
}

.acts .btn {
  flex: 1;
  padding: 0 10px;
}

.fav {
  flex: none;
  width: 48px;
  height: 48px;
  color: var(--dim);
}

.fav.on {
  color: #fff;
  background: var(--red);
  border-color: var(--red);
}
</style>
