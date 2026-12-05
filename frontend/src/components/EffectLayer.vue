<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { sfx } from '../sfx'
import { store } from '../store'
import Icon from './Icon.vue'
import PackArt from './PackArt.vue'

const router = useRouter()
const FLOATERS = new Set(['exp', 'coins', 'hp', 'prof', 'explore', 'damage'])
const floaters = ref([])
const queue = []
const current = ref(null)
let timer = null

watch(
  () => store.effects.length,
  () => {
    if (!store.effects.length) return
    const batch = store.effects.splice(0)
    let delay = 0
    let row = 0
    const packs = []
    const achievements = []
    for (const e of batch) {
      if (FLOATERS.has(e.type)) {
        const item = { ...e, x: 50 + (Math.random() * 8 - 4), row: row++ }
        setTimeout(() => {
          floaters.value.push(item)
          FLOATER_SOUND[e.type]?.(e)
          setTimeout(() => {
            floaters.value = floaters.value.filter((f) => f !== item)
          }, 1700)
        }, delay)
        delay += 220
      } else if (e.type === 'pack') packs.push(e)
      else if (e.type === 'achievement') achievements.push(e)
      else if (CARDS[e.type]) queue.push(e)
    }
    if (packs.length || achievements.length) queue.push({ type: 'rewards', packs, achievements })
    if (!current.value) setTimeout(next, row ? delay - 220 + 1400 : 0)
  },
)

const FLOATER_SOUND = {
  coins: () => sfx.coin(),
  hp: () => sfx.heal(),
  damage: (e) => (e.starburst ? sfx.starburst() : sfx.hit(!!e.crit)),
}
const CARD_SOUND = {
  levelup: () => sfx.levelup(),
  fullclear: () => sfx.fullclear(),
  skill: () => sfx.skill(),
  boss_appear: () => sfx.bossAppear(),
  boss_defeated: () => sfx.victory(),
  aincrad_cleared: () => sfx.grandVictory(),
  new_cycle: () => sfx.grandVictory(),
  dual_blades: () => sfx.starburst(),
  sidequest: () => sfx.bell(),
  festival: () => sfx.fullclear(),
  easter_egg: () => sfx.easterEgg(),
  title: () => sfx.bell(),
  story: () => sfx.bell(),
  rewards: () => sfx.rewards(),
}

function next() {
  clearTimeout(timer)
  current.value = queue.shift() || null
  if (current.value) CARD_SOUND[current.value.type]?.()
  if (current.value) {
    const ms = {
      boss_appear: 4200,
      rewards: 5200,
      story: 4200,
      aincrad_cleared: 7000,
      dual_blades: 5500,
      easter_egg: 5000,
      festival: 5000,
      sidequest: 4200,
    }[current.value.type] || 3000
    timer = setTimeout(next, ms)
  }
}

function go(to) {
  queue.length = 0
  next()
  router.push(to)
}

function floaterText(e) {
  if (e.type === 'exp') return `+${e.amount} EXP`
  if (e.type === 'coins') return `+${e.amount} 柯尔`
  if (e.type === 'hp') return `HP +${e.amount}`
  if (e.type === 'prof') return `${e.goal} 熟练度 +${e.amount}`
  if (e.type === 'explore') return `迷宫探索 +${e.amount}%`
  return `${e.amount}`
}

const CARDS = {
  levelup: (e) => ({ tag: 'LEVEL UP', title: `Lv.${e.level}`, sub: '等级突破', theme: 'gold', icon: 'up' }),
  fullclear: (e) => ({
    tag: 'ALL CLEAR',
    title: e.backfill ? '昨日全清' : '今日全清',
    sub: [`EXP +${e.exp}`, e.hp ? `HP +${e.hp}` : '', e.coins ? `柯尔 +${e.coins}` : ''].filter(Boolean).join('　'),
    theme: 'gold',
    icon: 'star',
  }),
  skill: (e) => ({ tag: 'SWORD SKILL', title: `【${e.move}】`, sub: `「${e.goal}」晋入${e.rank}，领悟新剑技`, theme: 'purple', icon: 'spark' }),
  boss_appear: (e) => ({ tag: 'WARNING', title: e.name, sub: `第 ${e.floor} 层王座厅巨门开启 · ${e.desc}`, theme: 'red', icon: 'skull' }),
  boss_defeated: (e) => ({
    tag: 'CONQUERED',
    title: `讨伐【${e.name}】`,
    sub: [e.defeat, `EXP +${e.exp}　柯尔 +${e.coins}`].filter(Boolean).join('\n'),
    theme: 'gold',
    icon: 'crown',
  }),
  aincrad_cleared: (e) => ({
    tag: 'AINCRAD CLEARED',
    title: '浮游城解放！',
    sub: [e.defeat, `第 100 层红玉宫彻底攻略 · EXP +${e.exp}　柯尔 +${e.coins}`].filter(Boolean).join('\n'),
    theme: 'gold',
    icon: 'crown',
  }),
  new_cycle: (e) => ({
    tag: 'NEW CYCLE EX',
    title: `第 ${e.cycle} 周目启程`,
    sub: '保留全部武装、剑技与回忆，再度踏入起始之城镇！',
    theme: 'purple',
    icon: 'spark',
  }),
  dual_blades: (e) => ({
    tag: 'UNIQUE SKILL',
    title: e.title || '独特技能 · 二刀流',
    sub: e.sub,
    theme: 'purple',
    icon: 'swords',
  }),
  sidequest: (e) => ({
    tag: e.completed ? 'SIDE QUEST CLEAR' : 'SIDE QUEST',
    title: e.title,
    sub: e.completed ? `异闻完结 · ${e.stage}` : `推进至新篇章 · ${e.stage}`,
    theme: e.completed ? 'gold' : 'purple',
    icon: 'book',
  }),
  festival: (e) => ({
    tag: e.tag || 'FESTIVAL',
    title: e.name,
    sub: e.story,
    theme: 'gold',
    icon: 'star',
  }),
  easter_egg: (e) => ({
    tag: 'EASTER EGG',
    title: `彩蛋 · ${e.name}`,
    sub: e.story,
    theme: 'purple',
    icon: 'spark',
  }),
  title: (e) => ({ tag: 'NEW TITLE', title: `【${e.name}】`, sub: e.desc, theme: 'ink', icon: 'medal' }),
  story: (e) => ({ tag: 'CHRONICLE', title: `${e.chapter} · ${e.title}`, sub: e.location, theme: 'purple', icon: 'book' }),
}
</script>

<template>
  <div class="floaters" aria-live="polite">
    <div
      v-for="f in floaters"
      :key="f._id"
      class="floater"
      :class="[f.type, { crit: f.crit, starburst: f.starburst }]"
      :style="{ left: f.x + '%', top: `calc(24% + ${f.row * 50}px)` }"
    >
      <small v-if="f.type === 'damage'">{{ f.starburst ? '★ 16-HIT STARBURST · ' : f.crit ? 'CRITICAL! ' : '' }}{{ f.move }}</small>
      {{ floaterText(f) }}
    </div>
  </div>

  <Transition name="pop" mode="out-in">
    <div v-if="current" :key="current._id || current.type" class="overlay" @click="next">
      <div v-if="current.type === 'rewards'" class="mat card-mat">
        <div class="rcard linen ink-frame">
          <div class="tag">SPOILS OF WAR</div>
          <h3>战利品结算</h3>
          <div v-if="current.packs.length" class="packs">
            <div v-for="p in current.packs.slice(0, 4)" :key="p.id" class="pk">
              <PackArt :pack="p" :width="66" />
              <span>{{ p.name }}</span>
            </div>
          </div>
          <ul v-if="current.achievements.length" class="achs">
            <li v-for="a in current.achievements" :key="a.name">
              <Icon name="trophy" :size="16" />
              <b>{{ a.name }}</b>
              <span>{{ a.flavor || a.desc }}</span>
            </li>
          </ul>
          <div class="btns">
            <button v-if="current.packs.length" class="btn small" @click.stop="go('/supply')">前往解封</button>
            <button v-if="current.achievements.length" class="btn small gold" @click.stop="go('/trophies')">前往功勋录</button>
          </div>
        </div>
      </div>
      <div v-else class="mat card-mat">
        <div class="ecard linen ink-frame" :class="CARDS[current.type](current).theme">
          <div v-if="current.type === 'boss_appear' && current.sprite" class="boss-art">
            <img :src="current.sprite" :alt="current.name" />
          </div>
          <div v-else-if="current.type === 'boss_defeated'" class="ic crystal">
            <img src="/sprites/aincrad/items/teleport-crystal.png" alt="转移水晶" />
          </div>
          <div v-else-if="current.type === 'story'" class="ic crystal">
            <img src="/sprites/aincrad/items/corridor-crystal.png" alt="回廊水晶" />
          </div>
          <div v-else class="ic"><Icon :name="CARDS[current.type](current).icon" :size="26" /></div>
          <div class="tag">{{ CARDS[current.type](current).tag }}</div>
          <div class="title">{{ CARDS[current.type](current).title }}</div>
          <div class="sub">{{ CARDS[current.type](current).sub }}</div>
          <div v-if="current.type === 'story'" class="btns" style="margin-top: 14px">
            <button class="btn small" @click.stop="go('/story')">翻阅编年史</button>
          </div>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.floaters {
  position: fixed;
  inset: 0;
  z-index: 74;
  pointer-events: none;
}

.floater {
  position: absolute;
  transform: translateX(-50%);
  padding: 5px 14px;
  border-radius: 999px;
  background: #fff;
  border: 2px solid var(--ink);
  box-shadow: 0 6px 14px rgba(34, 29, 51, 0.18);
  font-weight: 900;
  font-size: 17px;
  white-space: nowrap;
  text-align: center;
  animation: float 1.7s linear forwards;
  will-change: transform, opacity;
}

.floater small {
  display: block;
  font-size: 11px;
  letter-spacing: 0.12em;
  color: var(--muted);
}

.exp {
  color: var(--exp);
}

.coins {
  color: var(--gold);
}

.prof {
  color: var(--purple);
  font-size: 14px;
}

.explore,
.hp {
  color: var(--green);
}

.damage {
  color: var(--orange);
  font-size: 24px;
  border-radius: 16px;
}

.damage.crit {
  color: var(--red);
  font-size: 30px;
  background: #fff4e0;
}

.damage.starburst {
  color: #362078;
  font-size: 32px;
  background: linear-gradient(110deg, #dff6ff, #ece0ff 55%, #fff0d6);
  border-color: #6c43e0;
  box-shadow: 0 0 22px rgba(108, 67, 224, 0.45);
}

@keyframes float {
  0% {
    opacity: 0;
    transform: translate(-50%, 18px) scale(0.6);
    animation-timing-function: cubic-bezier(0.34, 1.7, 0.5, 1);
  }
  22% {
    opacity: 1;
    transform: translate(-50%, 0) scale(1);
    animation-timing-function: linear;
  }
  70% {
    opacity: 1;
    transform: translate(-50%, -10px) scale(1);
    animation-timing-function: cubic-bezier(0.5, 0, 0.75, 0);
  }
  100% {
    opacity: 0;
    transform: translate(-50%, -44px) scale(0.94);
  }
}

.overlay {
  position: fixed;
  inset: 0;
  z-index: 75;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: rgba(34, 29, 51, 0.45);
}

.card-mat {
  width: 100%;
  max-width: 360px;
}

.ecard,
.rcard {
  padding: 24px 20px 20px;
  text-align: center;
}

.ic {
  width: 56px;
  height: 56px;
  margin: 0 auto 10px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--ink);
  color: var(--gold-2);
  box-shadow: 0 0 0 5px var(--gold-soft);
}

.ic.crystal img {
  width: 36px;
  height: 36px;
  object-fit: contain;
  image-rendering: pixelated;
}

.boss-art {
  width: 118px;
  height: 118px;
  margin: -4px auto 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 18px;
  border: 2.5px solid var(--ink);
  background: linear-gradient(180deg, #321828, #632436);
  box-shadow: 0 0 0 5px #fbd5d6;
}

.boss-art img {
  width: 108px;
  height: 108px;
  object-fit: contain;
  image-rendering: pixelated;
}

.purple .ic {
  color: #cbb8ff;
  box-shadow: 0 0 0 5px #e6dcff;
}

.red .ic {
  background: var(--red);
  color: #fff;
  box-shadow: 0 0 0 5px #fbd5d6;
}

.tag {
  font-size: 12px;
  font-weight: 900;
  letter-spacing: 0.45em;
  color: var(--gold);
}

.purple .tag {
  color: var(--purple);
}

.red .tag {
  color: var(--red);
}

.title {
  margin: 4px 0 6px;
  font-size: 28px;
  font-weight: 900;
  letter-spacing: 0.05em;
  line-height: 1.25;
}

.sub {
  font-size: 14px;
  font-weight: 600;
  color: var(--ink-2);
  white-space: pre-line;
}

.rcard h3 {
  margin: 4px 0 14px;
  font-size: 24px;
  font-weight: 900;
  letter-spacing: 0.3em;
}

.packs {
  display: flex;
  justify-content: center;
  gap: 14px;
  margin-bottom: 14px;
}

.pk {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  font-weight: 800;
}

.pk :deep(.name),
.pk :deep(.cnt),
.pk :deep(.brand) {
  display: none;
}

.achs {
  margin: 0 0 14px;
  padding: 0;
  list-style: none;
  text-align: left;
}

.achs li {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  border-top: 1.5px dashed var(--line-strong);
  font-size: 13px;
  color: var(--gold);
}

.achs b {
  color: var(--ink);
  white-space: nowrap;
}

.achs span {
  color: var(--muted);
  font-size: 12px;
}

.btns {
  display: flex;
  justify-content: center;
  gap: 8px;
}

.pop-enter-active {
  transition: opacity 0.25s;
}

.pop-enter-active .mat {
  animation: cardin 0.6s cubic-bezier(0.2, 1.35, 0.4, 1);
}

.pop-leave-active {
  transition: opacity 0.2s;
}

.pop-leave-active .mat {
  transition: transform 0.2s ease-in;
}

.pop-leave-to .mat {
  transform: scale(0.92) translateY(10px);
}

.pop-enter-from,
.pop-leave-to {
  opacity: 0;
}

@keyframes cardin {
  from {
    transform: translateY(40px) scale(0.7) rotate(-4deg);
  }
  to {
    transform: translateY(0) scale(1) rotate(0);
  }
}
</style>
