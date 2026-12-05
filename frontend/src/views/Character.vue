<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { ATTRS, fmtDay, fmtNum } from '../constants'
import { fx, sfx } from '../sfx'
import { loadMeta, loadState, pushEffects, setPlayer, store, toast } from '../store'
import Icon from '../components/Icon.vue'
import PixelSprite from '../components/PixelSprite.vue'
import RadarChart from '../components/RadarChart.vue'
import Sheet from '../components/Sheet.vue'

const router = useRouter()
const canVibrate = typeof navigator !== 'undefined' && 'vibrate' in navigator
function toggleSound() {
  fx.sound = !fx.sound
  if (fx.sound) setTimeout(() => sfx.check(2), 30)
}
function toggleHaptics() {
  fx.haptics = !fx.haptics
  if (fx.haptics) sfx.equip()
}
const data = ref(null)
const sheet = ref(null) // 'titles' | 'settings'
const busy = ref(false)
const form = ref({})

const TIMEZONES = ['Asia/Singapore', 'Asia/Shanghai', 'Asia/Hong_Kong', 'Asia/Taipei', 'Asia/Tokyo', 'Europe/London', 'America/New_York', 'America/Los_Angeles', 'UTC']

async function load() {
  try {
    const [c] = await Promise.all([api('GET', '/api/character'), loadMeta()])
    data.value = c
  } catch (e) {
    toast(e.message, 'error')
  }
}
onMounted(load)

const p = computed(() => data.value?.player)
const skills = computed(() => (data.value?.skills || []).filter((s) => !s.archived))
const archivedSkills = computed(() => (data.value?.skills || []).filter((s) => s.archived && s.proficiency > 0))
const timezones = computed(() => (p.value && !TIMEZONES.includes(p.value.settings.timezone) ? [p.value.settings.timezone, ...TIMEZONES] : TIMEZONES))

function openSettings() {
  const st = p.value.settings
  form.value = { name: p.value.name, weapon: p.value.start_weapon, difficulty: st.difficulty, day_start_hour: st.day_start_hour, timezone: st.timezone }
  sheet.value = 'settings'
}

async function patch(body, message) {
  busy.value = true
  try {
    await api('PATCH', '/api/player', body)
    await Promise.all([load(), loadState()])
    if (message) toast(message)
    return true
  } catch (e) {
    toast(e.message, 'error')
    return false
  } finally {
    busy.value = false
  }
}

async function wear(key) {
  if (await patch(key ? { title_key: key } : { clear_title: true }, key ? '已佩戴称号' : '已卸下称号')) sheet.value = null
}

async function saveSettings() {
  if (await patch(form.value, '设置已保存')) sheet.value = null
}

async function logout() {
  await api('POST', '/api/logout')
  store.session = null
  store.state = null
  router.replace('/login')
}

let dayTaps = 0
let dayTimer = null
async function tapLinkStart() {
  dayTaps += 1
  clearTimeout(dayTimer)
  dayTimer = setTimeout(() => { dayTaps = 0 }, 1500)
  if (dayTaps >= 3) {
    dayTaps = 0
    try {
      const res = await api('POST', '/api/easter-eggs/link_start', {})
      setPlayer(res.player)
      pushEffects(res.effects)
      sfx.easterEgg()
      toast('LINK START! —— 潜行记忆已唤醒')
    } catch {
      /* ignore */
    }
  }
}

async function exportBackup() {
  try {
    const snap = await api('GET', '/api/export')
    const blob = new Blob([JSON.stringify(snap, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `lifequest-records-${snap.today || 'export'}.json`
    a.click()
    URL.revokeObjectURL(url)
    toast('全部记录已导出')
  } catch (e) {
    toast(e.message, 'error')
  }
}

const DIFF_DESC = {
  gentle: '未达成单项 -5 HP（单日上限 -20），重伤损失 5% 当前级 EXP',
  standard: '未达成单项 -10 HP（单日上限 -30），重伤损失 10% 当前级 EXP',
  hardcore: '未达成单项 -15 HP（单日上限 -50），重伤损失 20% 当前级 EXP',
}
</script>

<template>
  <div class="page">
    <header class="page-head">
      <div>
        <div class="sub">ADVENTURER</div>
        <h1>剑士档案</h1>
      </div>
      <span class="spacer" />
      <button v-if="p" class="icon-btn" aria-label="设置" @click="openSettings"><Icon name="gear" :size="21" /></button>
    </header>

    <template v-if="p">
      <section class="mat">
        <div class="profile linen ink-frame">
          <div class="top">
            <div class="avatar"><PixelSprite :base="p.avatar.base" :rarity="p.avatar.rarity" :seed="p.avatar.seed" :name="p.avatar.name" :size="84" /></div>
            <div class="info">
              <div class="name">{{ p.name }}</div>
              <button class="title-btn" @click="sheet = 'titles'">
                {{ p.title ? '【' + p.title + '】' : '未佩戴称号' }}
                <Icon name="right" :size="14" :stroke="2.4" />
              </button>
              <div class="muted small">{{ p.weapon_role }} · {{ p.region }}</div>
              <div class="muted small" @click="tapLinkStart">
                征战第 {{ data.stats.days_since_start }} 日<template v-if="p.cycle > 1"> · 第 {{ p.cycle }} 周目</template>
              </div>
            </div>
            <div class="lv"><small>LEVEL</small><b class="num">{{ p.level }}</b></div>
          </div>
          <div class="stats">
            <div><b class="num">{{ data.stats.total_checkins }}</b><span>累计达成</span></div>
            <div><b class="num gold">{{ data.stats.full_clear_days }}</b><span>全清日数</span></div>
            <div><b class="num">{{ data.stats.best_clear_streak }}</b><span>最高连捷</span></div>
            <div><b class="num">{{ fmtNum(p.total_exp) }}</b><span>历战经验</span></div>
            <div><b class="num">{{ fmtNum(data.stats.max_damage) }}</b><span>最高伤害</span></div>
            <div><b class="num red">{{ data.stats.deaths }}</b><span>重伤撤退</span></div>
          </div>
        </div>
      </section>

      <nav class="entries">
        <RouterLink to="/story" class="entry">
          <span class="ei" style="background: linear-gradient(180deg, #9a80ff, #6244d4)"><Icon name="book" :size="22" /></span>
          <div>
            <b>攻略编年史</b>
            <small class="num">已记录 {{ p.chronicle?.unlocked ?? 1 }}/{{ p.chronicle?.total ?? 1 }}</small>
          </div>
          <span v-if="p.badges.story" class="badge">{{ p.badges.story }}</span>
        </RouterLink>
        <RouterLink to="/sidequests" class="entry">
          <span class="ei" style="background: linear-gradient(180deg, #e8836b, #c04a33)"><Icon name="spark" :size="22" /></span>
          <div>
            <b>艾恩葛朗特异闻</b>
            <small class="num">已完结 {{ p.sidequests?.completed ?? 0 }}/{{ p.sidequests?.total ?? 10 }}</small>
          </div>
          <span v-if="p.badges.sidequests" class="badge">{{ p.badges.sidequests }}</span>
        </RouterLink>
        <RouterLink to="/trophies" class="entry">
          <span class="ei" style="background: linear-gradient(180deg, #f0c35e, #c0841f)"><Icon name="trophy" :size="22" /></span>
          <div>
            <b>攻略功勋</b>
            <small class="num">{{ p.trophies.achieved }}/{{ p.trophies.total }}</small>
          </div>
          <span v-if="p.badges.achievements" class="badge">{{ p.badges.achievements }}</span>
        </RouterLink>
        <RouterLink to="/shop" class="entry">
          <span class="ei" style="background: linear-gradient(180deg, #5fc28e, #2f9a64)"><Icon name="shop" :size="22" /></span>
          <div>
            <b>城镇商会</b>
            <small class="num">{{ fmtNum(p.coins) }} 柯尔</small>
          </div>
        </RouterLink>
        <RouterLink :to="{ path: '/calendar', query: { tab: 'week' } }" class="entry">
          <span class="ei" style="background: linear-gradient(180deg, #7ea2f0, #3f6fc4)"><Icon name="chart" :size="22" /></span>
          <div>
            <b>情报战报</b>
            <small>阿尔戈记录</small>
          </div>
        </RouterLink>
        <RouterLink :to="{ path: '/story', query: { tab: 'festivals' } }" class="entry">
          <span class="ei" style="background: linear-gradient(180deg, #f3a463, #d1682a)"><Icon name="star" :size="22" /></span>
          <div>
            <b>艾恩葛朗特历法</b>
            <small>{{ p.festival ? (p.festivals?.length ? p.festivals.map((f) => f.tag).join('、') : p.festival.tag) + ' 进行中' : p.next_festival ? p.next_festival.tag + ' 倒数 ' + p.next_festival.days_until + ' 天' : '年度活动' }}</small>
          </div>
          <span v-if="p.badges.festival" class="badge">{{ p.badges.festival }}</span>
        </RouterLink>
      </nav>

      <section v-if="p.dual_blades" class="card dual-card">
        <span class="dual-pill">UNIQUE SKILL</span>
        <b>二刀流 · Dual Blades</b>
        <p>隐藏独特技能已觉醒。领主讨伐会心一击时有概率发动十六连击「星爆气流斩」（累计发动 {{ p.starburst_count || 0 }} 次）。</p>
      </section>

      <div class="section-title"><h2>能力五维</h2></div>
      <section class="card">
        <RadarChart :values="p.attributes" :size="250" />
      </section>

      <div class="section-title"><h2>剑技熟练度</h2><span class="right num">MAX 1000</span></div>
      <section class="card skills">
        <div v-if="!skills.length" class="empty">尚无修习中的技能</div>
        <div class="list">
          <div v-for="s in skills" :key="s.id" class="skill">
            <div class="row">
              <span class="attr-tag" :style="{ background: ATTRS[s.attribute].color }">{{ s.attribute }}</span>
              <b class="sn">{{ s.name }}</b>
              <span class="rank" :class="'t' + s.tier">{{ s.rank }}</span>
              <span class="spacer" />
              <span class="num muted small">{{ s.proficiency }}</span>
            </div>
            <div class="track">
              <div class="bar"><i :style="{ width: s.proficiency / 10 + '%', background: 'linear-gradient(90deg,#9a80ff,#7b5ce6)' }" /></div>
              <span v-for="t in store.meta?.skill_tiers || []" :key="t" class="tick" :style="{ left: t / 10 + '%' }" />
            </div>
            <div v-if="s.moves.length" class="moves">
              <span v-for="m in s.moves" :key="m" class="move">{{ m }}</span>
            </div>
            <div v-else-if="s.next_tier_at" class="muted tiny">距领悟首式剑技尚差 {{ s.next_tier_at - s.proficiency }} 熟练度</div>
          </div>
        </div>
        <details v-if="archivedSkills.length" class="archived">
          <summary>封存技能（{{ archivedSkills.length }}）</summary>
          <div v-for="s in archivedSkills" :key="s.id" class="row small muted arch-row">
            <span>{{ s.name }}</span><span class="spacer" /><span>{{ s.rank }} {{ s.proficiency }}</span>
          </div>
        </details>
      </section>

      <div class="section-title"><h2>持有称号</h2><span class="right">{{ data.titles.length }}</span></div>
      <section class="card">
        <div v-if="!data.titles.length" class="empty">尚未获得称号</div>
        <div class="chips">
          <button v-for="t in data.titles" :key="t.key" class="chip" :class="{ gold: t.key === p.title_key }" @click="wear(t.key)">{{ t.name }}</button>
        </div>
      </section>
    </template>
    <div v-else class="empty">加载中…</div>

    <Sheet :open="sheet === 'titles'" title="佩戴称号" @close="sheet = null">
      <div v-if="data && !data.titles.length" class="empty">尚未获得称号</div>
      <div v-if="data && data.titles.length" class="card list tl">
        <button v-for="t in data.titles" :key="t.key" class="trow" :class="{ on: t.key === p.title_key }" @click="wear(t.key)">
          <div>
            <b>【{{ t.name }}】</b>
            <div class="muted small">{{ t.desc }} · {{ fmtDay(t.day) }}</div>
          </div>
          <Icon v-if="t.key === p.title_key" name="check" :size="20" :stroke="2.6" />
        </button>
      </div>
      <button v-if="p?.title_key" class="btn ghost block" style="margin-top: 12px" @click="wear(null)">卸下称号</button>
    </Sheet>

    <Sheet :open="sheet === 'settings'" title="系统设置" @close="sheet = null">
      <div class="field">
        <label>音效与震动</label>
        <div class="fx-row">
          <div class="seg fx-seg">
            <button type="button" :class="{ on: fx.sound }" @click="toggleSound">
              <Icon :name="fx.sound ? 'volume' : 'mute'" :size="18" /> 音效{{ fx.sound ? '开' : '关' }}
            </button>
            <button type="button" :class="{ on: fx.haptics && canVibrate }" :disabled="!canVibrate" @click="toggleHaptics">
              震动{{ canVibrate ? (fx.haptics ? '开' : '关') : '不支持' }}
            </button>
          </div>
          <input
            v-model.number="fx.volume"
            class="vol"
            type="range"
            min="0.1"
            max="1"
            step="0.05"
            aria-label="音量"
            :disabled="!fx.sound"
            @change="sfx.check(2)"
          />
        </div>
        <div class="hint">即时生效，只保存在这台设备上。iPhone 网页无法调用震动；手机静音时音效也会静音。</div>
      </div>
      <form v-if="store.meta" @submit.prevent="saveSettings">
        <div class="field">
          <label>剑士名号</label>
          <input v-model="form.name" class="input" maxlength="40" />
        </div>
        <div class="field">
          <label>初始兵刃</label>
          <div class="seg weapons3">
            <button v-for="w in store.meta.weapons" :key="w.key" type="button" :class="{ on: form.weapon === w.key }" @click="form.weapon = w.key">
              {{ w.name }}
            </button>
          </div>
        </div>
        <div class="field">
          <label>战局强度</label>
          <div class="seg">
            <button v-for="d in store.meta.difficulties" :key="d.key" type="button" :class="{ on: form.difficulty === d.key }" @click="form.difficulty = d.key">
              {{ d.label }}
            </button>
          </div>
          <div class="hint">{{ DIFF_DESC[form.difficulty] }}</div>
        </div>
        <div class="grid2">
          <div class="field">
            <label>每日日界</label>
            <select v-model.number="form.day_start_hour" class="select">
              <option v-for="h in 13" :key="h - 1" :value="h - 1">{{ String(h - 1).padStart(2, '0') }}:00</option>
            </select>
          </div>
          <div class="field">
            <label>所在时区</label>
            <select v-model="form.timezone" class="select">
              <option v-for="tz in timezones" :key="tz" :value="tz">{{ tz }}</option>
            </select>
          </div>
        </div>
        <button class="btn block" type="submit" :disabled="busy">保存设置</button>
      </form>
      <button class="btn ghost block" style="margin-top: 10px" @click="exportBackup">导出全部记录（JSON）</button>
      <button class="btn danger block" style="margin-top: 10px" @click="logout"><Icon name="logout" :size="18" />断开连接</button>
    </Sheet>
  </div>
</template>

<style scoped>
.profile {
  padding: 16px;
}

.top {
  display: flex;
  align-items: center;
  gap: 14px;
}

.avatar {
  flex: none;
  width: 96px;
  height: 96px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2.5px solid var(--ink);
  border-radius: 18px;
  background: linear-gradient(180deg, #bfe3ff 0 58%, #8fd18a 58%);
}

.info {
  flex: 1;
  min-width: 0;
}

.name {
  font-size: 24px;
  font-weight: 900;
  line-height: 1.2;
}

.title-btn {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  margin: 2px 0;
  padding: 0;
  border: none;
  background: none;
  color: var(--gold);
  font-size: 14px;
  font-weight: 900;
}

.small {
  font-size: 12px;
}

.tiny {
  font-size: 11.5px;
  margin-top: 6px;
}

.lv {
  align-self: flex-start;
  text-align: right;
}

.lv small {
  display: block;
  font-size: 10px;
  font-weight: 900;
  letter-spacing: 0.3em;
  color: var(--muted);
}

.lv b {
  font-size: 44px;
  font-weight: 900;
  line-height: 1;
}

.stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  margin-top: 16px;
  border-top: 1.5px solid #e0d8c8;
}

.stats div {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 10px 0 2px;
}

.stats div:nth-child(n + 4) {
  border-top: 1.5px dashed #e0d8c8;
}

.stats b {
  font-size: 20px;
  font-weight: 900;
}

.stats span {
  font-size: 11px;
  font-weight: 700;
  color: var(--muted);
  letter-spacing: 0.1em;
}

.gold {
  color: var(--gold);
}

.red {
  color: var(--red);
}

.entries {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-top: 14px;
}

.dual-card {
  margin-top: 12px;
  padding: 12px 14px;
  border-color: #9e82f0;
  background: linear-gradient(135deg, #eef9ff, #f3ecff);
}

.dual-pill {
  display: inline-block;
  padding: 1px 7px;
  border-radius: 999px;
  background: #4b2fa8;
  color: #fff;
  font-size: 10px;
  font-weight: 900;
  letter-spacing: 0.16em;
  margin-right: 6px;
}

.dual-card b {
  font-size: 14.5px;
  color: #362078;
}

.dual-card p {
  margin: 5px 0 0;
  font-size: 12px;
  line-height: 1.55;
  color: var(--ink-2);
}

.entry {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 12px;
  border-radius: 16px;
  border: 1.5px solid var(--line);
  background: var(--card);
  color: var(--ink);
  text-decoration: none;
}

.ei {
  flex: none;
  width: 42px;
  height: 42px;
  border-radius: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: inset 0 -3px 0 rgba(0, 0, 0, 0.15);
}

.entry b {
  display: block;
  font-size: 14px;
  font-weight: 900;
}

.entry small {
  display: block;
  font-size: 11.5px;
  color: var(--muted);
  font-weight: 700;
}

.entry .badge {
  top: 6px;
  right: 8px;
  border-color: var(--card);
}

.skills {
  padding: 6px 16px;
}

.skill {
  padding: 12px 0;
}

.sn {
  font-size: 15px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.rank {
  padding: 1px 8px;
  border-radius: 999px;
  background: var(--paper-2);
  font-size: 11px;
  font-weight: 900;
  white-space: nowrap;
}

.rank.t3,
.rank.t4 {
  background: #e6dcff;
  color: var(--purple);
}

.rank.t5 {
  background: var(--gold-soft);
  color: #8a5a0c;
}

.track {
  position: relative;
  margin-top: 8px;
}

.tick {
  position: absolute;
  top: -2px;
  width: 2px;
  height: 13px;
  margin-left: -1px;
  background: var(--card);
}

.moves {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 8px;
}

.move {
  padding: 2px 9px;
  border-radius: 6px;
  background: var(--ink);
  color: #e8dfff;
  font-size: 12px;
  font-weight: 800;
}

.archived {
  padding: 10px 0;
  border-top: 1.5px dashed var(--line);
  font-size: 13px;
  color: var(--muted);
}

.arch-row {
  padding: 4px 0;
}

.tl {
  padding: 2px 14px;
}

.trow {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 0;
  border: none;
  border-radius: 0;
  background: none;
  text-align: left;
}

.trow > div {
  flex: 1;
}

.trow.on b {
  color: var(--gold);
}

.fx-row {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.fx-seg button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.fx-seg button:disabled {
  opacity: 0.5;
}

.vol {
  width: 100%;
  accent-color: var(--gold);
}

.vol:disabled {
  opacity: 0.4;
}

.weapons3 button {
  flex: 1 1 calc(33% - 6px);
}
</style>
