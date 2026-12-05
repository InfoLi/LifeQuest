<script setup>
import { computed, ref, watch } from 'vue'
import { api } from '../api'
import { ATTRS, EVENT_STYLE, KINDS, fmtDay, fmtNum } from '../constants'
import { toast } from '../store'
import Icon from './Icon.vue'
import PixelSprite from './PixelSprite.vue'

const props = defineProps({ kind: { type: String, required: true } }) // week | month
const offset = ref(0)
const data = ref(null)
const picked = ref(null)

async function load() {
  try {
    data.value = await api('GET', `/api/report/${props.kind}?offset=${offset.value}`)
    picked.value = null
  } catch (e) {
    toast(e.message, 'error')
  }
}
watch(
  () => props.kind,
  () => {
    offset.value = 0
    load()
  },
  { immediate: true },
)

function shift(d) {
  offset.value = Math.max(0, offset.value + d)
  load()
}

const WD = ['一', '二', '三', '四', '五', '六', '日']
const title = computed(() => {
  if (!data.value) return ''
  const [y, m] = data.value.start.split('-').map(Number)
  if (props.kind === 'month') return `${y} 年 ${m} 月`
  return `${fmtDay(data.value.start)} – ${fmtDay(data.value.end)}`
})
const s = computed(() => data.value?.summary)
const rate = computed(() => (s.value?.rate == null ? null : Math.round(s.value.rate * 100)))
const diff = computed(() => {
  if (s.value?.rate == null || data.value?.prev?.rate == null) return null
  return Math.round((s.value.rate - data.value.prev.rate) * 100)
})
const bars = computed(() =>
  (s.value?.series || []).map((d, i) => ({
    ...d,
    ratio: d.total ? d.done / d.total : 0,
    label: props.kind === 'week' ? WD[i] : Number(d.day.slice(8)),
    showLabel: props.kind === 'week' || [1, 5, 10, 15, 20, 25].includes(Number(d.day.slice(8))),
    empty: d.total == null,
  })),
)
const attrRows = computed(() => {
  const a = data.value?.attributes || {}
  const max = Math.max(1, ...Object.values(a))
  return Object.keys(ATTRS)
    .map((k) => ({ k, n: a[k] || 0, ratio: (a[k] || 0) / max }))
    .sort((x, y) => y.n - x.n)
})
const ring = computed(() => {
  const c = 2 * Math.PI * 42
  return { c, off: c * (1 - (rate.value ?? 0) / 100) }
})
</script>

<template>
  <div v-if="data" class="report">
    <div class="pnav">
      <button class="icon-btn" aria-label="上一期" :disabled="!data.has_prev" @click="shift(1)"><Icon name="left" :size="20" :stroke="2.4" /></button>
      <div class="pt">
        <b class="num">{{ title }}</b>
        <span v-if="data.in_progress" class="chip small gold">进行中</span>
      </div>
      <button class="icon-btn" aria-label="下一期" :disabled="offset === 0" @click="shift(-1)"><Icon name="right" :size="20" :stroke="2.4" /></button>
    </div>

    <div v-if="!data.has_data" class="card empty">该周期尚无征战记录</div>
    <template v-else>
      <!-- headline + Argo intelligence briefing -->
      <section class="mat">
        <div class="hero linen ink-frame">
          <div class="hero-top">
            <div class="gauge">
              <svg viewBox="0 0 100 100" width="108" height="108">
                <circle cx="50" cy="50" r="42" class="trk" />
                <circle cx="50" cy="50" r="42" class="val" :stroke-dasharray="ring.c" :stroke-dashoffset="ring.off" />
              </svg>
              <div class="gv">
                <b class="num">{{ rate ?? '–' }}<small v-if="rate != null">%</small></b>
                <span>日常达成率</span>
              </div>
            </div>
            <div class="hl">
              <div v-if="diff != null" class="delta" :class="{ up: diff >= 0 }">
                <Icon :name="diff >= 0 ? 'up' : 'down'" :size="14" :stroke="2.6" />
                较上{{ kind === 'week' ? '周' : '月' }} {{ diff >= 0 ? '+' : '' }}{{ diff }}%
              </div>
              <ul class="notes">
                <li v-for="n in data.notes" :key="n">{{ n }}</li>
              </ul>
            </div>
          </div>
          <div v-if="data.briefing" class="argo">
            <span v-if="data.briefing.avatar" class="argo-av">
              <img :src="data.briefing.avatar" :alt="data.briefing.speaker" />
            </span>
            <div class="argo-body">
              <div class="argo-who">
                <b>{{ data.briefing.speaker }}</b>
                <span>{{ data.briefing.role }}</span>
              </div>
              <p>「{{ data.briefing.lead }}」</p>
            </div>
          </div>
        </div>
      </section>

      <div class="tiles">
        <div class="tile"><b class="num gold">{{ s.full_clear_days }}</b><span>全清日数</span></div>
        <div class="tile"><b class="num">{{ s.checkins }}</b><span>达成次数</span></div>
        <div class="tile"><b class="num">+{{ fmtNum(s.exp) }}</b><span>获得 EXP</span></div>
        <div class="tile"><b class="num">+{{ fmtNum(s.coins) }}</b><span>获得柯尔</span></div>
        <div class="tile"><b class="num red">{{ s.hp_loss ? '-' + s.hp_loss : 0 }}</b><span>损伤 HP</span></div>
        <div class="tile"><b class="num">{{ data.loot.count }}</b><span>战利品</span></div>
      </div>

      <!-- daily chart -->
      <div class="section-title"><h2>逐日战况</h2></div>
      <section class="card chart">
        <div class="plot" :class="kind">
          <button
            v-for="b in bars"
            :key="b.day"
            class="col"
            :class="{ on: picked === b.day, empty: b.empty }"
            :disabled="b.empty"
            :aria-label="`${fmtDay(b.day)} 达成 ${b.done}/${b.total}`"
            @click="picked = picked === b.day ? null : b.day"
          >
            <span class="track">
              <Icon v-if="b.full_clear" class="star" name="star" :size="kind === 'week' ? 14 : 9" :stroke="2.4" />
              <i v-if="!b.empty" :class="{ full: b.full_clear }" :style="{ height: Math.max(b.total ? 3 : 0, b.ratio * 100) + '%' }" />
            </span>
            <small :style="{ visibility: b.showLabel ? 'visible' : 'hidden' }">{{ b.label }}</small>
          </button>
        </div>
        <div v-if="picked" class="readout">
          <template v-for="b in bars.filter((x) => x.day === picked)" :key="b.day">
            <b>{{ fmtDay(b.day) }}</b>
            <span>日常 {{ b.done }}/{{ b.total }}<template v-if="b.checkins > b.done"> · 总计 {{ b.checkins }} 次</template></span>
            <span v-if="b.full_clear" class="gold">★ 全清</span>
          </template>
        </div>
      </section>

      <!-- per goal -->
      <div class="section-title"><h2>委托明细</h2></div>
      <section class="card list goals">
        <div v-if="!data.goals.length" class="empty">无委托记录</div>
        <div v-for="g in data.goals" :key="g.id" class="grow">
          <span class="attr-tag" :style="{ background: ATTRS[g.attribute].color }">{{ g.attribute }}</span>
          <div class="gm">
            <div class="row">
              <b class="gn">{{ g.name }}</b>
              <span class="chip small">{{ KINDS[g.kind].name }}</span>
              <span class="spacer" />
              <b class="num">{{ g.done }}<small v-if="g.possible" class="muted">/{{ g.possible }}</small></b>
            </div>
            <div v-if="g.rate != null" class="bar thin"><i :style="{ width: g.rate * 100 + '%', background: g.rate >= 0.8 ? 'var(--green)' : g.rate >= 0.5 ? 'var(--gold)' : 'var(--red)' }" /></div>
          </div>
        </div>
      </section>

      <!-- attributes -->
      <div class="section-title"><h2>五维精进</h2><span class="right">达成次数</span></div>
      <section class="card attrs">
        <div v-for="a in attrRows" :key="a.k" class="arow">
          <span class="attr-tag" :style="{ background: ATTRS[a.k].color }">{{ ATTRS[a.k].name }}</span>
          <div class="bar"><i :style="{ width: a.ratio * 100 + '%', background: 'var(--ink-2)' }" /></div>
          <b class="num">{{ a.n }}</b>
        </div>
      </section>

      <!-- highlights -->
      <template v-if="data.highlights.length || data.loot.best.length || data.redeemed.length">
        <div class="section-title"><h2>前线高光</h2></div>
        <section class="card">
          <div v-if="data.loot.best.length" class="loot">
            <div v-for="(it, i) in data.loot.best" :key="i" class="lt">
              <PixelSprite :base="it.base" :rarity="it.rarity" :seed="it.seed" :name="it.name" :size="40" />
              <span><b :class="`rt-${it.rarity}`">{{ it.rarity }}</b> {{ it.name }}</span>
            </div>
          </div>
          <ul class="hls">
            <li v-for="(h, i) in data.highlights" :key="i">
              <span class="hi" :style="{ background: (EVENT_STYLE[h.kind] || EVENT_STYLE.system).color }">
                <Icon :name="(EVENT_STYLE[h.kind] || EVENT_STYLE.system).icon" :size="12" :stroke="2.4" />
              </span>
              <span class="spacer">{{ h.text }}</span>
              <small class="muted">{{ fmtDay(h.day) }}</small>
            </li>
            <li v-for="(r, i) in data.redeemed" :key="'r' + i">
              <span class="hi emoji">{{ r.icon }}</span>
              <span class="spacer">在城镇商会兑换【{{ r.name }}】</span>
            </li>
          </ul>
        </section>
      </template>
    </template>
  </div>
  <div v-else class="empty">加载中…</div>
</template>

<style scoped>
.pnav {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
}

.pnav .icon-btn:disabled {
  opacity: 0.35;
}

.pt {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-size: 17px;
}

.hero {
  padding: 16px;
}

.hero-top {
  display: flex;
  align-items: center;
  gap: 16px;
}

.argo {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  margin-top: 12px;
  padding-top: 11px;
  border-top: 1.5px dashed var(--line-strong);
}

.argo-av {
  flex: none;
  width: 48px;
  height: 48px;
  border-radius: 12px;
  border: 2px solid var(--ink);
  background: var(--paper-2);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.argo-av img {
  width: 44px;
  height: 44px;
  object-fit: contain;
  image-rendering: pixelated;
}

.argo-body {
  flex: 1;
  min-width: 0;
}

.argo-who {
  display: flex;
  align-items: baseline;
  gap: 6px;
}

.argo-who b {
  font-size: 13px;
  font-weight: 900;
  color: var(--gold);
}

.argo-who span {
  font-size: 11px;
  font-weight: 700;
  color: var(--muted);
}

.argo p {
  margin: 3px 0 0;
  font-size: 13px;
  line-height: 1.5;
  font-weight: 600;
  color: var(--ink-2);
}

.gauge {
  position: relative;
  flex: none;
}

.gauge svg {
  display: block;
  transform: rotate(-90deg);
}

.trk {
  fill: none;
  stroke: #e9e2d4;
  stroke-width: 9;
}

.val {
  fill: none;
  stroke: var(--gold);
  stroke-width: 9;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.8s;
}

.gv {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.gv b {
  font-size: 28px;
  font-weight: 900;
  line-height: 1;
}

.gv small {
  font-size: 14px;
}

.gv span {
  margin-top: 3px;
  font-size: 10.5px;
  font-weight: 800;
  color: var(--muted);
}

.hl {
  flex: 1;
  min-width: 0;
}

.delta {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  border-radius: 999px;
  background: #fde8e8;
  color: var(--red);
  font-size: 12.5px;
  font-weight: 900;
}

.delta.up {
  background: #def3e7;
  color: var(--green);
}

.notes {
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
  font-size: 13px;
  font-weight: 700;
  color: var(--ink-2);
}

.notes li + li {
  margin-top: 3px;
}

.tiles {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-top: 14px;
}

.tile {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 10px 4px;
  border-radius: 14px;
  border: 1.5px solid var(--line);
  background: var(--card);
}

.tile b {
  font-size: 20px;
  font-weight: 900;
}

.tile span {
  font-size: 11px;
  font-weight: 700;
  color: var(--muted);
}

.gold {
  color: var(--gold);
}

.red {
  color: var(--red);
}

.chart {
  padding: 16px 12px 24px;
}

.plot {
  display: flex;
  align-items: stretch;
  height: 150px;
  border-bottom: 1.5px solid var(--line-strong);
}

.plot.week {
  gap: 10px;
  padding: 0 6px;
}

.plot.month {
  gap: 2px;
}

.col {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  padding: 0;
  border: none;
  background: none;
}

.track {
  position: relative;
  flex: 1;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.track i {
  display: block;
  width: 100%;
  border-radius: 4px 4px 0 0;
  background: #8b97c9;
  transition: height 0.6s cubic-bezier(0.2, 0.8, 0.2, 1);
}

.week .track i {
  max-width: 30px;
}

.track i.full {
  background: var(--gold);
}

.col.on .track i {
  background: var(--ink);
}

.col.empty .track {
  background: repeating-linear-gradient(0deg, transparent 0 6px, rgba(0, 0, 0, 0.03) 6px 7px);
}

.star {
  position: absolute;
  top: -2px;
  color: var(--gold);
}

.col small {
  position: relative;
  top: 18px;
  height: 0;
  font-size: 11px;
  font-weight: 800;
  color: var(--muted);
  text-align: center;
  white-space: nowrap;
}

.readout {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 24px;
  margin-top: 26px;
  margin-bottom: -12px;
  font-size: 13px;
}

.goals {
  padding: 2px 14px;
}

.grow {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 0;
}

.gm {
  flex: 1;
  min-width: 0;
}

.gn {
  font-size: 14.5px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.thin {
  height: 6px;
  margin-top: 6px;
}

.attrs {
  display: grid;
  gap: 10px;
}

.arow {
  display: grid;
  grid-template-columns: 52px 1fr 34px;
  align-items: center;
  gap: 10px;
}

.arow b {
  text-align: right;
}

.loot {
  display: grid;
  gap: 6px;
  margin-bottom: 8px;
  padding-bottom: 10px;
  border-bottom: 1.5px dashed var(--line);
}

.lt {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13.5px;
  font-weight: 700;
}

.hls {
  margin: 0;
  padding: 0;
  list-style: none;
}

.hls li {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 7px 0;
  font-size: 13px;
}

.hi {
  flex: none;
  width: 20px;
  height: 20px;
  margin-top: 1px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

.hi.emoji {
  background: none;
  font-size: 15px;
}
</style>
