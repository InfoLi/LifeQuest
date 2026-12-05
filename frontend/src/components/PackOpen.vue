<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { RARITY, RARITY_ORDER } from '../constants'
import { reducedMotion, springs, tilt } from '../motion'
import { buzz, fx, sfx } from '../sfx'
import { pushEffects, store } from '../store'
import Icon from './Icon.vue'
import ItemCard from './ItemCard.vue'
import ItemTile from './ItemTile.vue'
import PackArt from './PackArt.vue'

const router = useRouter()
const phase = ref('seal') // seal | burst | reveal | summary
const torn = ref(0)
const blast = ref(false)
const index = ref(0)
const flipped = ref(false)
const charging = ref(false)
const chargeMs = ref(0)
const flash = ref(false)
const quake = ref(false)

const timers = []
const later = (fn, ms) => timers.push(setTimeout(fn, ms))
const clearTimers = () => timers.splice(0).forEach(clearTimeout)

const opening = computed(() => store.opening)
const cards = computed(() =>
  [...(opening.value?.items || [])].sort(
    (a, b) => RARITY_ORDER.indexOf(a.rarity) - RARITY_ORDER.indexOf(b.rarity) || a.score - b.score,
  ),
)
const current = computed(() => cards.value[index.value])
const best = computed(() => cards.value[cards.value.length - 1])
const remaining = computed(() => cards.value.length - index.value - 1)
const rank = (r) => RARITY_ORDER.indexOf(r)
const rayColor = computed(() =>
  current.value && (flipped.value || charging.value) && phase.value === 'reveal'
    ? RARITY[current.value.rarity].glow
    : 'rgba(255,255,255,.25)',
)
const particles = computed(() => {
  if (!current.value || !flipped.value) return []
  const k = rank(current.value.rarity)
  if (k < 1) return []
  const n = [0, 14, 22, 34, 46][k]
  return Array.from({ length: n }, (_, i) => ({
    a: (360 / n) * i + Math.random() * 12,
    d: 120 + Math.random() * 120 + k * 20,
    s: 5 + Math.random() * 7,
    delay: 0.16 + Math.random() * 0.12,
  }))
})

// ---------- element handles (function refs survive keyed transitions) ----------
let packNode = null
let slotNode = null
let tiltNode = null
let dragNode = null
const setPack = (el) => el && (packNode = el)
function setSlot(el) {
  if (!el) return
  slotNode = el
  tiltNode = el.querySelector('.tilt')
  dragNode = el.querySelector('.drag')
  // size the card back (and the deck behind it) to this card's face
  const h = el.querySelector('.front .icard')?.offsetHeight
  if (h) el.parentElement?.style.setProperty('--fh', h + 'px')
}

const packTilt = tilt(() => packNode, { max: 14 })
const cardTilt = tilt(() => tiltNode, { max: 9 })
const drag = springs(
  { x: 0, y: 0 },
  ({ x, y }) => {
    if (dragNode) dragNode.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) rotate(${(x * 0.05).toFixed(2)}deg)`
  },
  { stiffness: 260, damping: 22 },
)

watch(opening, (o) => {
  clearTimers()
  if (!o) {
    packTilt.stop()
    cardTilt.stop()
    return
  }
  phase.value = 'seal'
  torn.value = 0
  blast.value = false
  index.value = 0
  flipped.value = false
  charging.value = false
  sfx.sheetOpen()
  nextTick(() => packTilt.start())
})

onBeforeUnmount(() => {
  clearTimers()
  packTilt.stop()
  cardTilt.stop()
  drag.stop()
})

// ---------- 1. the seal: tap, or drag it to the right ----------
let press = null

function packDown(e) {
  if (phase.value !== 'seal') return
  e.currentTarget.setPointerCapture?.(e.pointerId)
  press = { x: e.clientX, y: e.clientY, lastX: e.clientX, lastT: e.timeStamp, moved: false, grain: torn.value, tick: Math.floor(torn.value * 5) }
  packTilt.point(e)
  sfx.grab()
}

function packMove(e) {
  if (phase.value !== 'seal') return
  if (!press) {
    if (e.pointerType === 'mouse') packTilt.point(e)
    return
  }
  packTilt.point(e)
  const dx = e.clientX - press.x
  if (Math.abs(dx) > 6 || Math.abs(e.clientY - press.y) > 6) press.moved = true
  const p = Math.min(1, Math.max(torn.value, dx / 190))
  if (p > torn.value) {
    const speed = Math.min(1, Math.abs(e.clientX - press.lastX) / Math.max(1, e.timeStamp - press.lastT))
    torn.value = p
    if (p - press.grain > 0.022) {
      sfx.tear(p, speed)
      press.grain = p
    }
    const tick = Math.floor(p * 5)
    if (tick > press.tick) {
      press.tick = tick
      buzz(5)
    }
  }
  press.lastX = e.clientX
  press.lastT = e.timeStamp
  if (torn.value >= 0.8) {
    press = null
    tear()
  }
}

function packUp() {
  if (!press) return
  const tapped = !press.moved
  press = null
  packTilt.release()
  if (phase.value === 'seal' && (tapped || torn.value >= 0.45)) tear()
}

function packLeave(e) {
  if (!press && e.pointerType === 'mouse') packTilt.release()
}

// Finish the rip quickly, rattle, then blow the coffer open.
function tear() {
  if (phase.value !== 'seal') return
  phase.value = 'burst'
  packTilt.release()
  const from = torn.value
  const dur = 80 + 260 * (1 - from)
  const start = performance.now()
  let grain = from
  const step = (now) => {
    const t = Math.min(1, Math.max(0, (now - start) / dur))
    torn.value = from + (1 - from) * t * t
    if (torn.value - grain > 0.04) {
      sfx.tear(torn.value, 0.8)
      grain = torn.value
    }
    if (t < 1) requestAnimationFrame(step)
    else burst()
  }
  requestAnimationFrame(step)
}

function burst() {
  if (!opening.value) return
  sfx.burst()
  later(() => (blast.value = true), 330)
  later(() => {
    phase.value = 'reveal'
    packTilt.stop()
    sfx.deal()
    nextTick(() => cardTilt.start())
  }, 640)
  later(() => (blast.value = false), 1100)
}

// ---------- 2. cards: tap to turn over, tap or flick away for the next ----------
let cp = null

function cardDown(e) {
  if (charging.value) return
  e.currentTarget.setPointerCapture?.(e.pointerId)
  cp = { x: e.clientX, y: e.clientY, hist: [[e.timeStamp, e.clientX]], moved: false }
  cardTilt.point(e)
}

function cardMove(e) {
  if (!cp) {
    if (e.pointerType === 'mouse' && !charging.value) cardTilt.point(e)
    return
  }
  cardTilt.point(e)
  const dx = e.clientX - cp.x
  const dy = e.clientY - cp.y
  if (Math.hypot(dx, dy) > 8) cp.moved = true
  cp.hist.push([e.timeStamp, e.clientX])
  if (cp.hist.length > 5) cp.hist.shift()
  if (flipped.value && cp.moved) drag.jump({ x: dx, y: dy * 0.3 })
}

function cardUp(e) {
  if (!cp) return
  const p = cp
  cp = null
  cardTilt.release()
  if (!p.moved) return tapCard()
  if (!flipped.value) return
  const dx = e.clientX - p.x
  const [t0, x0] = p.hist[0]
  const vx = (e.clientX - x0) / Math.max(1, e.timeStamp - t0)
  if (Math.abs(dx) > 90 || Math.abs(vx) > 0.55) next(Math.sign(dx || vx))
  else drag.set({ x: 0, y: 0 })
}

function cardCancel() {
  if (!cp) return
  cp = null
  cardTilt.release()
  drag.set({ x: 0, y: 0 })
}

function cardLeave(e) {
  if (!cp && e.pointerType === 'mouse') cardTilt.release()
}

function tapCard() {
  if (charging.value) return
  if (!flipped.value) reveal()
  else next(-1)
}

// Rarer cards hold back a moment: the card trembles and the light gathers.
function reveal() {
  const k = rank(current.value.rarity)
  const wait = reducedMotion() ? (k >= 3 ? 350 : 0) : [0, 0, 240, 800, 1250][k]
  if (!wait) return turnOver()
  chargeMs.value = wait
  charging.value = true
  cardTilt.release()
  sfx.charge(wait / 1000)
  later(turnOver, wait)
}

function turnOver() {
  charging.value = false
  flipped.value = true
  const r = current.value.rarity
  sfx.flip()
  later(() => sfx.reveal(r), 170)
  if (rank(r) >= 3) {
    later(() => {
      flash.value = true
      quake.value = true
    }, 190)
    later(() => (flash.value = false), 700)
    later(() => (quake.value = false), 720)
  }
}

function next(dir) {
  slotNode?.style.setProperty('--dir', dir)
  if (index.value >= cards.value.length - 1) {
    slotNode?.classList.add('gone')
    sfx.deal()
    later(toSummary, 220)
    return
  }
  sfx.deal()
  flipped.value = false
  index.value++
  nextTick(() => {
    drag.jump({ x: 0, y: 0 })
    cardTilt.reset()
  })
}

function toSummary() {
  clearTimers()
  charging.value = false
  flash.value = false
  quake.value = false
  phase.value = 'summary'
  cardTilt.stop()
  sfx.summary()
}

function close(to) {
  clearTimers()
  const effects = opening.value?.effects
  store.opening = null
  pushEffects(effects)
  if (to) router.push(to)
}
</script>

<template>
  <Transition name="open">
    <div v-if="opening" class="open" :class="[`ph-${phase}`, { quake }]" :style="{ '--rc': rayColor }">
      <div class="rays" :class="{ hot: charging }" />
      <button class="mute" :aria-label="fx.sound ? '关闭音效' : '开启音效'" @click="fx.sound = !fx.sound">
        <Icon :name="fx.sound ? 'volume' : 'mute'" :size="20" />
      </button>

      <Transition name="stage" mode="out-in" :duration="{ enter: 700, leave: 140 }">
        <!-- 1. unseal -->
        <div v-if="phase === 'seal' || phase === 'burst'" key="seal" class="stage">
          <div class="eyebrow">LOOT COFFER</div>
          <div
            class="pack-wrap"
            data-nosfx
            @pointerdown="packDown"
            @pointermove="packMove"
            @pointerup="packUp"
            @pointercancel="packUp"
            @pointerleave="packLeave"
          >
            <div :ref="setPack" class="pack-tilt" style="--glare: 1">
              <div class="pack-fx" :class="{ rattle: phase === 'burst' && !blast, gone: blast }">
                <PackArt :pack="opening.pack" :width="210" :torn="torn" />
              </div>
            </div>
          </div>
          <div class="seal-cue" :class="{ hide: phase === 'burst' }"><span class="arrow">⟶</span> UNSEAL</div>
        </div>

        <!-- 2. reveal cards one by one -->
        <div v-else-if="phase === 'reveal' && current" key="reveal" class="stage reveal">
          <div class="count num">{{ index + 1 }} / {{ cards.length }}</div>
          <div class="cardzone">
            <TransitionGroup name="deck">
              <div v-for="n in Math.min(2, remaining)" :key="n" class="deck" :style="{ '--n': n }" />
            </TransitionGroup>
            <Transition name="card">
              <div
                :key="index"
                :ref="setSlot"
                class="slot"
                :class="[`r-${current.rarity}`, { charging, on: flipped }]"
                :style="{ '--rc': RARITY[current.rarity].glow, '--charge': chargeMs + 'ms' }"
                data-nosfx
                @pointerdown="cardDown"
                @pointermove="cardMove"
                @pointerup="cardUp"
                @pointercancel="cardCancel"
                @pointerleave="cardLeave"
              >
                <div class="drag">
                  <div class="tilt">
                    <div class="flipper">
                      <div class="face cback">
                        <div class="back-inner">
                          <div class="emb">LQ</div>
                          <div class="back-t">AINCRAD</div>
                        </div>
                      </div>
                      <div class="face front">
                        <div class="front-in">
                          <ItemCard :item="current" />
                          <div v-if="rank(current.rarity) >= 2" class="holo" />
                          <div class="glare" />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </Transition>
            <div class="burst">
              <i
                v-for="(p, i) in particles"
                :key="index + '-' + i"
                :style="{
                  '--a': p.a + 'deg',
                  '--d': p.d + 'px',
                  width: p.s + 'px',
                  height: p.s + 'px',
                  background: RARITY[current.rarity].color,
                  animationDelay: p.delay + 's',
                }"
              />
            </div>
          </div>
          <div class="foot">
            <Transition name="rname">
              <span v-if="flipped" :key="index" class="rname" :class="`rt-${current.rarity}`">{{ RARITY[current.rarity].name }} · {{ current.rarity }}</span>
            </Transition>
            <button v-if="cards.length > 1" class="skip" @click="toSummary">全部揭晓</button>
          </div>
          <div class="tip">{{ !flipped ? '轻点翻开' : remaining ? '轻点或左右滑走 · 下一件' : '轻点或滑走 · 查看全部' }}</div>
        </div>

        <!-- 3. summary -->
        <div v-else-if="phase === 'summary'" key="summary" class="stage summary">
          <div class="eyebrow">SPOILS OF WAR</div>
          <h2>{{ opening.pack.name }}</h2>
          <div class="grid" :class="{ one: cards.length === 1 }">
            <ItemTile
              v-for="(it, i) in cards"
              :key="it.id"
              :item="it"
              class="tile-in"
              :class="{ top: it === best && rank(it.rarity) >= 2 }"
              :style="{ '--i': i }"
            />
          </div>
          <p class="best">
            至高：<b :class="`rt-${best.rarity}`">{{ best.rarity }}</b>【{{ best.name }}】评分 {{ best.score }}
          </p>
          <div class="btns">
            <button class="btn ghost" @click="close('/bag')">前往行囊</button>
            <button class="btn gold" @click="close()">收 入</button>
          </div>
        </div>
      </Transition>

      <div v-if="blast" class="blast" />
      <div v-if="flash" class="flash" />
    </div>
  </Transition>
</template>

<style scoped>
.open {
  position: fixed;
  inset: 0;
  z-index: 70;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: radial-gradient(circle at 50% 42%, #e6def8 0%, #bdb5cf 55%, #9e98ad 100%);
  touch-action: none;
  user-select: none;
  -webkit-user-select: none;
}

.open-enter-active {
  transition: opacity 0.3s ease-out;
}

.open-leave-active {
  transition: opacity 0.25s ease-in;
}

.open-enter-from,
.open-leave-to {
  opacity: 0;
}

.rays {
  position: absolute;
  left: 50%;
  top: 42%;
  width: 900px;
  height: 900px;
  margin: -450px 0 0 -450px;
  background: repeating-conic-gradient(from 0deg, var(--rc) 0deg 8deg, transparent 8deg 24deg);
  -webkit-mask: radial-gradient(circle, #000 0, transparent 62%);
  mask: radial-gradient(circle, #000 0, transparent 62%);
  animation: spin 24s linear infinite;
  opacity: 0.7;
  transition: --rc 0.5s, opacity 0.4s;
  will-change: transform;
}

.rays.hot {
  opacity: 1;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.mute {
  position: absolute;
  top: calc(var(--safe-top) + 14px);
  right: 16px;
  z-index: 3;
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.55);
  color: var(--ink);
}

.stage {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18px;
  width: 100%;
  max-width: 420px;
  padding: calc(var(--safe-top) + 20px) 20px calc(var(--safe-bottom) + 20px);
}

.quake .stage {
  animation: quake 0.5s cubic-bezier(0.36, 0.07, 0.19, 0.97);
}

@keyframes quake {
  10%,
  90% {
    transform: translate(-1px, 1px);
  }
  20%,
  80% {
    transform: translate(3px, -2px);
  }
  30%,
  50%,
  70% {
    transform: translate(-5px, 2px);
  }
  40%,
  60% {
    transform: translate(5px, -1px);
  }
}

/* stage changes: pack drops in, cards rise out of the coffer */
.stage-enter-active .pack-wrap {
  animation: drop-in 0.7s cubic-bezier(0.34, 1.4, 0.5, 1) both;
}

.stage-enter-active .cardzone {
  animation: rise-in 0.65s cubic-bezier(0.2, 1.25, 0.4, 1) both;
}

.stage-enter-active .count,
.stage-enter-active .foot,
.stage-enter-active .tip {
  animation: fade-in 0.4s 0.2s ease-out both;
}

.stage-leave-active {
  transition: opacity 0.14s ease-in;
}

.stage-leave-to {
  opacity: 0;
}

@keyframes drop-in {
  from {
    opacity: 0;
    transform: translateY(-60px) scale(0.86);
  }
}

@keyframes rise-in {
  from {
    opacity: 0;
    transform: translateY(110px) scale(0.72);
  }
  30% {
    opacity: 1;
  }
}

@keyframes fade-in {
  from {
    opacity: 0;
  }
}

.eyebrow {
  font-size: 12px;
  font-weight: 900;
  letter-spacing: 0.5em;
  color: var(--ink-2);
}

/* ----- the coffer ----- */

.pack-wrap {
  padding: 18px 30px;
  cursor: grab;
  perspective: 900px;
  touch-action: none;
}

.pack-tilt {
  will-change: transform;
}

.pack-fx {
  animation: bob 3.4s ease-in-out infinite;
}

@keyframes bob {
  50% {
    transform: translateY(-8px);
  }
}

.pack-fx.rattle {
  animation: rattle 0.33s linear;
}

@keyframes rattle {
  0% {
    transform: translate(0, 0) rotate(0);
  }
  20% {
    transform: translate(-2px, 1px) rotate(-1.5deg);
  }
  40% {
    transform: translate(3px, -1px) rotate(2deg) scale(1.02);
  }
  60% {
    transform: translate(-4px, 2px) rotate(-2.5deg) scale(1.04);
  }
  80% {
    transform: translate(4px, -2px) rotate(3deg) scale(1.06);
  }
  100% {
    transform: translate(0, 0) rotate(0) scale(1.08);
  }
}

.pack-fx.gone {
  animation: blow 0.32s cubic-bezier(0.5, 0, 0.75, 0) forwards;
}

@keyframes blow {
  from {
    transform: scale(1.08);
    filter: brightness(1.4);
  }
  to {
    opacity: 0;
    transform: translateY(70px) scale(0.8);
    filter: brightness(2.2);
  }
}

.blast {
  position: absolute;
  left: 50%;
  top: 40%;
  width: 260px;
  height: 260px;
  margin: -130px 0 0 -130px;
  border-radius: 50%;
  background: radial-gradient(circle, #fff 0%, rgba(255, 255, 255, 0.85) 22%, rgba(255, 246, 220, 0.4) 45%, rgba(255, 255, 255, 0) 70%);
  pointer-events: none;
  animation: blast 0.75s cubic-bezier(0.1, 0.7, 0.3, 1) forwards;
}

@keyframes blast {
  from {
    opacity: 1;
    transform: scale(0.2);
  }
  to {
    opacity: 0;
    transform: scale(3.6);
  }
}

.seal-cue {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 16px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.6);
  font-size: 11.5px;
  font-weight: 900;
  letter-spacing: 0.35em;
  color: var(--ink);
  transition: opacity 0.2s, transform 0.3s;
}

.seal-cue.hide {
  opacity: 0;
  transform: translateY(8px);
}

.arrow {
  display: inline-block;
  letter-spacing: 0;
  animation: nudge 1.2s ease-in-out infinite;
}

@keyframes nudge {
  50% {
    transform: translateX(6px);
  }
}

/* ----- the cards ----- */

.count {
  padding: 3px 14px;
  border-radius: 999px;
  background: var(--ink);
  color: #fff;
  font-size: 13px;
  font-weight: 900;
  letter-spacing: 0.2em;
}

.cardzone {
  position: relative;
  width: min(340px, 88vw);
  height: min(540px, calc(100dvh - 230px));
}

.deck {
  position: absolute;
  left: 0;
  right: 0;
  top: 50%;
  height: var(--fh, 80%);
  border-radius: 20px;
  border: 6px solid #efe7d7;
  background: var(--ink);
  box-shadow: 0 0 0 2px var(--ink), 0 10px 24px rgba(34, 29, 51, 0.25);
  transform: translateY(-50%) translateY(calc(var(--n) * 12px)) scale(calc(1 - var(--n) * 0.045));
  opacity: calc(1 - var(--n) * 0.3);
  transition: transform 0.45s cubic-bezier(0.2, 1.2, 0.4, 1), opacity 0.3s;
}

.deck-leave-active {
  transition: opacity 0.25s;
}

.deck-leave-to {
  opacity: 0;
}

.slot {
  position: absolute;
  inset: 0;
  cursor: pointer;
  touch-action: none;
}

.drag {
  width: 100%;
  height: 100%;
  perspective: 1300px;
  will-change: transform;
}

.tilt,
.flipper {
  position: relative;
  width: 100%;
  height: 100%;
  transform-style: preserve-3d;
}

.tilt {
  will-change: transform;
}

.flipper {
  transition: transform var(--charge, 0ms) ease-in;
}

.slot.charging .flipper {
  transform: scale(1.05);
}

.slot.on .flipper {
  animation: turn 0.8s cubic-bezier(0.25, 0.85, 0.3, 1) forwards;
}

@keyframes turn {
  0% {
    transform: rotateY(0) scale(1);
  }
  45% {
    transform: rotateY(-115deg) scale(1.1);
  }
  72% {
    transform: rotateY(-188deg) scale(1.03);
  }
  100% {
    transform: rotateY(-180deg) scale(1);
  }
}

.face {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  backface-visibility: hidden;
  -webkit-backface-visibility: hidden;
}

.front-in {
  position: relative;
  width: 100%;
}

.slot.charging .cback {
  animation: tremble 0.09s linear infinite;
}

@keyframes tremble {
  0% {
    transform: translate(0, 0);
  }
  25% {
    transform: translate(-2px, 1px) rotate(-0.6deg);
  }
  50% {
    transform: translate(2px, -1px) rotate(0.6deg);
  }
  75% {
    transform: translate(-1px, -2px) rotate(-0.3deg);
  }
}

.back-inner {
  position: relative;
  width: 100%;
  height: var(--fh, 92%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  border-radius: 20px;
  border: 7px solid #efe7d7;
  background:
    repeating-linear-gradient(45deg, rgba(242, 196, 90, 0.12) 0 2px, transparent 2px 14px),
    repeating-linear-gradient(-45deg, rgba(242, 196, 90, 0.12) 0 2px, transparent 2px 14px),
    var(--ink);
  box-shadow: 0 0 0 2px var(--ink), 0 0 60px 10px var(--rc), 0 18px 40px rgba(34, 29, 51, 0.35);
  animation: pulse 1.4s ease-in-out infinite;
}

.slot.charging .back-inner {
  animation: pulse-hot 0.3s ease-in-out infinite alternate;
}

@keyframes pulse {
  50% {
    box-shadow: 0 0 0 2px var(--ink), 0 0 80px 22px var(--rc), 0 18px 40px rgba(34, 29, 51, 0.35);
  }
}

@keyframes pulse-hot {
  to {
    box-shadow: 0 0 0 2px var(--ink), 0 0 110px 40px var(--rc), 0 18px 40px rgba(34, 29, 51, 0.35);
  }
}

.slot.charging .back-inner::after {
  content: "";
  position: absolute;
  inset: -12px;
  border-radius: 28px;
  border: 2px solid var(--rc);
  box-shadow: 0 0 16px var(--rc), inset 0 0 16px var(--rc);
  animation: converge 0.45s ease-in infinite;
  pointer-events: none;
}

@keyframes converge {
  from {
    opacity: 0;
    transform: scale(1.07);
  }
  55% {
    opacity: 1;
  }
  to {
    opacity: 0;
    transform: scale(0.97);
  }
}

.emb {
  width: 92px;
  height: 92px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  border: 3px solid var(--gold-2);
  color: var(--gold-2);
  font-size: 30px;
  font-weight: 900;
  letter-spacing: 0.1em;
}

.back-t {
  color: #d8d2e6;
  font-size: 12px;
  font-weight: 900;
  letter-spacing: 0.45em;
}

.front {
  transform: rotateY(180deg);
}

/* light that follows the tilt */
.glare,
.holo {
  position: absolute;
  pointer-events: none;
}

.glare {
  inset: 0;
  border-radius: 20px;
  background: radial-gradient(farthest-corner circle at var(--gx, 50%) var(--gy, 40%), rgba(255, 255, 255, 0.55) 0%, rgba(255, 255, 255, 0.14) 28%, rgba(255, 255, 255, 0) 60%);
  mix-blend-mode: soft-light;
}

.holo {
  inset: 7px;
  border-radius: 14px;
  background: linear-gradient(
    115deg,
    transparent 22%,
    rgba(255, 95, 162, 0.6) 36%,
    rgba(255, 211, 107, 0.6) 43%,
    rgba(107, 255, 184, 0.6) 50%,
    rgba(79, 195, 255, 0.6) 57%,
    rgba(166, 107, 255, 0.6) 64%,
    transparent 78%
  );
  background-size: 260% 260%;
  background-position: var(--gx, 50%) var(--gy, 50%);
  mix-blend-mode: color-dodge;
  opacity: 0.22;
}

.r-SSR .holo {
  opacity: 0.3;
}

.r-UR .holo {
  opacity: 0.42;
}

/* next card: the old one is flung away, the next rises off the deck */
.card-leave-active {
  transition: transform 0.42s cubic-bezier(0.3, 0.6, 0.4, 1), opacity 0.42s ease-in;
  pointer-events: none;
}

.card-leave-to,
.slot.gone {
  opacity: 0;
  transform: translate(calc(var(--dir, 1) * 120%), -6%) rotate(calc(var(--dir, 1) * 16deg));
}

.slot.gone {
  transition: transform 0.3s cubic-bezier(0.3, 0.6, 0.4, 1), opacity 0.3s ease-in;
}

.card-enter-active {
  transition: transform 0.5s cubic-bezier(0.2, 1.2, 0.4, 1), opacity 0.2s;
}

.card-enter-from {
  opacity: 0.6;
  transform: translateY(12px) scale(0.955);
}

.burst {
  position: absolute;
  left: 50%;
  top: 38%;
  pointer-events: none;
}

.burst i {
  position: absolute;
  left: 0;
  top: 0;
  border-radius: 2px;
  opacity: 0;
  animation: pop 0.9s ease-out forwards;
  box-shadow: 0 0 6px rgba(255, 255, 255, 0.9);
}

@keyframes pop {
  0% {
    opacity: 1;
    transform: rotate(var(--a)) translateX(0) scale(1);
  }
  100% {
    opacity: 0;
    transform: rotate(var(--a)) translateX(var(--d)) scale(0.4);
  }
}

.foot {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  min-height: 34px;
  font-size: 14px;
  font-weight: 800;
}

.rname {
  display: inline-block;
  font-size: 18px;
  font-weight: 900;
  letter-spacing: 0.2em;
}

.rname-enter-active {
  transition: transform 0.5s 0.2s cubic-bezier(0.34, 1.8, 0.5, 1), opacity 0.2s 0.2s;
}

.rname-enter-from {
  opacity: 0;
  transform: scale(0.4);
}

.rname-leave-active {
  display: none;
}

.skip {
  height: 32px;
  padding: 0 14px;
  border-radius: 999px;
  border: 1.5px solid var(--ink);
  background: rgba(255, 255, 255, 0.6);
  font-size: 12px;
  font-weight: 800;
}

.tip {
  margin-top: -8px;
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.2em;
  color: var(--ink-2);
  opacity: 0.7;
}

/* ----- summary ----- */

.summary h2 {
  margin-top: -10px;
  font-size: 24px;
  font-weight: 900;
  letter-spacing: 0.2em;
}

.grid {
  width: 100%;
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
}

.grid > * {
  width: calc((100% - 24px) / 3);
}

.grid.one > * {
  width: 150px;
}

.tile-in {
  animation: tile-in 0.55s cubic-bezier(0.34, 1.5, 0.5, 1) both;
  animation-delay: calc(0.12s + var(--i) * 0.06s);
}

@keyframes tile-in {
  from {
    opacity: 0;
    transform: translateY(24px) scale(0.6);
  }
}

.tile-in.top {
  animation:
    tile-in 0.55s cubic-bezier(0.34, 1.5, 0.5, 1) both,
    top-glow 1.8s ease-in-out infinite;
  animation-delay: calc(0.12s + var(--i) * 0.06s), 0.8s;
}

@keyframes top-glow {
  50% {
    filter: drop-shadow(0 0 14px rgba(255, 214, 120, 0.9));
  }
}

.best {
  margin: 0;
  font-size: 13px;
  font-weight: 700;
  text-align: center;
  animation: fade-in 0.4s 0.5s both;
}

.btns {
  width: 100%;
  display: flex;
  gap: 10px;
  animation: rise-btn 0.5s 0.55s cubic-bezier(0.2, 1.2, 0.4, 1) both;
}

@keyframes rise-btn {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
}

.btns .btn {
  flex: 1;
}

.flash {
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at 50% 45%, #fff 0%, #fff 30%, var(--rc) 100%);
  animation: flash 0.5s ease-out forwards;
  pointer-events: none;
}

@keyframes flash {
  from {
    opacity: 0.95;
  }
  to {
    opacity: 0;
  }
}
</style>
