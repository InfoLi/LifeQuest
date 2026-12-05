<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import { ATTRS, KINDS, fmtDay, fmtTime } from '../constants'
import { loadState, store, toast } from '../store'
import BackfillSheet from '../components/BackfillSheet.vue'
import Icon from '../components/Icon.vue'
import ReportView from '../components/ReportView.vue'
import Sheet from '../components/Sheet.vue'

const route = useRoute()
const router = useRouter()
const tab = ref(['week', 'month'].includes(route.query.tab) ? route.query.tab : 'cal')
watch(tab, (t) => router.replace({ query: t === 'cal' ? {} : { tab: t } }))

const today = computed(() => store.state?.today)
const ym = ref(null)
const data = ref(null)
const detail = ref(null)
const backfillOpen = ref(false)
const canBackfill = computed(() => detail.value?.can_backfill && store.state?.backfill?.goals.length > 0)

async function load() {
  try {
    data.value = await api('GET', `/api/calendar/${ym.value.y}/${ym.value.m}`)
  } catch (e) {
    toast(e.message, 'error')
  }
}

onMounted(async () => {
  const t = today.value || new Date().toISOString().slice(0, 10)
  const [y, m] = t.split('-').map(Number)
  ym.value = { y, m }
  await load()
})

function shift(delta) {
  let { y, m } = ym.value
  m += delta
  if (m < 1) [y, m] = [y - 1, 12]
  if (m > 12) [y, m] = [y + 1, 1]
  ym.value = { y, m }
  load()
}

const cells = computed(() => {
  if (!data.value) return []
  const blanks = Array.from({ length: data.value.first_weekday }, (_, i) => ({ blank: true, key: 'b' + i }))
  return [...blanks, ...data.value.days.map((d) => ({ ...d, key: d.day, n: Number(d.day.slice(8)) }))]
})

function level(d) {
  if (d.blank || d.state === 'none') return 'none'
  if (d.full_clear) return 'full'
  if (!d.total) return d.extra ? 'extra' : 'idle'
  const r = d.done / d.total
  if (d.state === 'today' && r < 1) return 'today'
  if (r === 0) return 'miss'
  return r >= 0.5 ? 'high' : 'low'
}

const summary = computed(() => {
  const days = (data.value?.days || []).filter((d) => d.state !== 'none')
  const total = days.reduce((a, d) => a + (d.total || 0), 0)
  const done = days.reduce((a, d) => a + (d.done || 0), 0)
  return {
    rate: total ? Math.round((done / total) * 100) : null,
    full: days.filter((d) => d.full_clear).length,
    checkins: days.reduce((a, d) => a + (d.done || 0) + (d.extra || 0), 0),
    hp: days.reduce((a, d) => a + (d.hp_loss || 0), 0),
  }
})

async function openDay(d) {
  if (d.blank || d.state === 'none') return
  try {
    const res = await api('GET', `/api/day/${d.day}`)
    if (res.can_backfill && !store.state) await loadState()
    detail.value = res
  } catch (e) {
    toast(e.message, 'error')
  }
}

function startBackfill() {
  detail.value = null
  backfillOpen.value = true
}
</script>

<template>
  <div class="page">
    <header class="page-head">
      <div>
        <div class="sub">CHRONO LOG</div>
        <h1>征战历</h1>
      </div>
    </header>

    <div class="tabs">
      <button :class="{ on: tab === 'cal' }" @click="tab = 'cal'">历表</button>
      <button :class="{ on: tab === 'week' }" @click="tab = 'week'">周报</button>
      <button :class="{ on: tab === 'month' }" @click="tab = 'month'">月报</button>
    </div>

    <div v-if="tab !== 'cal'" class="rep">
      <ReportView :kind="tab" />
    </div>

    <template v-else-if="ym">
      <section class="mat cal-mat">
        <div class="cal linen ink-frame">
          <div class="month-nav">
            <button class="icon-btn" aria-label="上个月" @click="shift(-1)"><Icon name="left" :size="20" :stroke="2.4" /></button>
            <b class="num">{{ ym.y }} 年 {{ ym.m }} 月</b>
            <button class="icon-btn" aria-label="下个月" @click="shift(1)"><Icon name="right" :size="20" :stroke="2.4" /></button>
          </div>
          <div class="week">
            <span v-for="w in ['一', '二', '三', '四', '五', '六', '日']" :key="w">{{ w }}</span>
          </div>
          <div class="grid">
            <button
              v-for="d in cells"
              :key="d.key"
              class="cell"
              :class="[d.blank ? 'blank' : 'lv-' + level(d), { today: d.state === 'today', hurt: d.hp_loss > 0 }]"
              :disabled="d.blank || d.state === 'none'"
              @click="openDay(d)"
            >
              <template v-if="!d.blank">
                <span class="n num">{{ d.n }}</span>
                <span v-if="d.backfilled" class="bf" title="含补签">补</span>
                <span v-if="d.full_clear" class="mark"><Icon name="star" :size="12" :stroke="2.6" /></span>
                <span v-else-if="d.state !== 'none' && d.total" class="frac num">{{ d.done }}/{{ d.total }}</span>
                <span v-else-if="d.state !== 'none' && d.extra" class="frac num">+{{ d.extra }}</span>
              </template>
            </button>
          </div>
          <div class="legend">
            <span><i class="lg lv-full" />全清</span>
            <span><i class="lg lv-high" />过半</span>
            <span><i class="lg lv-low" />推进</span>
            <span><i class="lg lv-miss" />空缺</span>
          </div>
        </div>
      </section>

      <div class="section-title"><h2>本月战果</h2></div>
      <div class="stats">
        <div class="tile"><b class="num">{{ summary.rate ?? '–' }}<small v-if="summary.rate !== null">%</small></b><span>日常达成率</span></div>
        <div class="tile"><b class="num gold">{{ summary.full }}</b><span>全清日数</span></div>
        <div class="tile"><b class="num">{{ summary.checkins }}</b><span>达成次数</span></div>
        <div class="tile"><b class="num red">{{ summary.hp }}</b><span>损伤 HP</span></div>
      </div>
      <button class="btn ghost block report-link" @click="tab = 'month'"><Icon name="chart" :size="18" />翻阅本月完整战报</button>
    </template>

    <Sheet :open="!!detail" :title="detail ? fmtDay(detail.day) + (detail.is_today ? '（今日）' : '') : ''" @close="detail = null">
      <template v-if="detail">
        <div class="chips">
          <span v-if="detail.full_clear" class="chip gold"><Icon name="star" :size="13" />全清</span>
          <span v-if="detail.hp_loss" class="chip hurt-chip">HP -{{ detail.hp_loss }}</span>
        </div>
        <div class="dt">已达成 · {{ detail.done.length }}</div>
        <div class="card list dl">
          <div v-if="!detail.done.length" class="empty">当日无出击记录</div>
          <div v-for="c in detail.done" :key="c.goal_id" class="di">
            <span class="attr-tag" :style="{ background: ATTRS[c.attribute].color }">{{ c.attribute }}</span>
            <div class="spacer">
              <div class="row">
                <b>{{ c.name }}</b>
                <span class="chip small">{{ KINDS[c.kind].name }}</span>
                <span v-if="c.backfill" class="chip small bf-chip">补签</span>
                <span class="spacer" />
                <span v-if="!c.backfill" class="muted num tm">{{ fmtTime(c.time) }}</span>
              </div>
              <div v-if="c.note" class="note">{{ c.note }}</div>
            </div>
          </div>
        </div>
        <template v-if="detail.missed.length">
          <div class="dt red">{{ detail.is_today ? '待肃清' : '未达成' }} · {{ detail.missed.length }}</div>
          <div class="card list dl">
            <div v-for="m in detail.missed" :key="m.goal_id" class="di missed">
              <span class="attr-tag" :style="{ background: ATTRS[m.attribute].color }">{{ m.attribute }}</span>
              <b>{{ m.name }}</b>
            </div>
          </div>
        </template>
        <button v-if="canBackfill" class="btn gold block bf-btn" @click="startBackfill">
          <Icon name="check" :size="18" :stroke="2.6" />补签这一天
        </button>
      </template>
    </Sheet>
    <BackfillSheet :open="backfillOpen" @close="backfillOpen = false" @done="load" />
  </div>
</template>

<style scoped>
.tabs {
  margin-bottom: 16px;
}

.cal {
  padding: 14px 12px 12px;
}

.month-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.month-nav b {
  font-size: 18px;
  font-weight: 900;
  letter-spacing: 0.08em;
}

.week,
.grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 5px;
}

.week span {
  text-align: center;
  font-size: 12px;
  font-weight: 900;
  color: var(--muted);
  padding-bottom: 4px;
}

.cell {
  position: relative;
  aspect-ratio: 1 / 1.08;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1px;
  padding: 0;
  border-radius: 10px;
  border: 1.5px solid transparent;
  background: #fff;
  color: var(--ink);
}

.cell.blank {
  visibility: hidden;
}

.n {
  font-size: 15px;
  font-weight: 900;
  line-height: 1.1;
}

.frac {
  font-size: 10px;
  font-weight: 800;
  opacity: 0.8;
}

.lv-none {
  background: transparent;
  color: var(--dim);
}

.lv-idle {
  background: #fff;
}

.lv-extra {
  background: #fff;
}

.lv-low {
  background: #dfe5f5;
}

.lv-high {
  background: #aebde8;
}

.lv-today {
  background: #fff;
}

.lv-miss {
  background: #fff;
  border: 1.5px dashed #e7a3a5;
  color: #c0474b;
}

.lv-full {
  background: linear-gradient(180deg, #f2c45a, #d9a53a);
  color: #fff;
  box-shadow: inset 0 -3px 0 rgba(0, 0, 0, 0.12);
}

.mark {
  display: flex;
  color: #fff;
}

.cell.today {
  border: 2.5px solid var(--ink);
}

.bf {
  position: absolute;
  top: 2px;
  left: 4px;
  font-size: 9px;
  font-weight: 900;
  color: var(--gold);
}

.bf-chip {
  border-color: #e6cf9f;
  background: var(--gold-soft);
  color: #5b3d0c;
}

.bf-btn {
  margin-top: 16px;
}

.cell.hurt::after {
  content: "";
  position: absolute;
  top: 4px;
  right: 4px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--red);
}

.legend {
  display: flex;
  justify-content: center;
  gap: 14px;
  margin-top: 12px;
  font-size: 11.5px;
  font-weight: 700;
  color: var(--muted);
}

.legend span {
  display: flex;
  align-items: center;
  gap: 5px;
}

.lg {
  width: 12px;
  height: 12px;
  border-radius: 4px;
  display: inline-block;
}

.stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}

.tile {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px 2px;
  border-radius: 14px;
  border: 1.5px solid var(--line);
  background: var(--card);
}

.tile b {
  font-size: 22px;
  font-weight: 900;
  line-height: 1.2;
}

.tile small {
  font-size: 13px;
}

.tile span {
  font-size: 11px;
  font-weight: 700;
  color: var(--muted);
}

.tile .gold {
  color: var(--gold);
}

.red {
  color: var(--red);
}

.report-link {
  margin-top: 14px;
}

.dt {
  margin: 16px 2px 8px;
  font-size: 12px;
  font-weight: 900;
  letter-spacing: 0.25em;
  color: var(--muted);
}

.dt.red {
  color: var(--red);
}

.hurt-chip {
  border-color: #f2b8b9;
  color: var(--red);
}

.dl {
  padding: 2px 14px;
}

.di {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 11px 0;
}

.di.missed {
  align-items: center;
  color: var(--muted);
}

.tm {
  font-size: 12px;
}

.note {
  margin-top: 4px;
  padding: 6px 10px;
  border-radius: 8px;
  background: var(--paper);
  font-size: 13px;
  color: var(--ink-2);
  white-space: pre-wrap;
}
</style>
