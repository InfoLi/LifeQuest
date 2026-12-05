<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import { EVENT_STYLE, fmtDay, fmtNum, fmtTime } from '../constants'
import { sfx } from '../sfx'
import { checkIn, loadState, pushEffects, setPlayer, store, toast } from '../store'
import BackfillSheet from '../components/BackfillSheet.vue'
import CountUp from '../components/CountUp.vue'
import Icon from '../components/Icon.vue'
import PixelSprite from '../components/PixelSprite.vue'
import QuestRow from '../components/QuestRow.vue'
import QuestSheet from '../components/QuestSheet.vue'
import Sheet from '../components/Sheet.vue'

const s = computed(() => store.state)
const p = computed(() => s.value?.player)
const busyId = ref(null)
const openId = ref(null)
const showAllLog = ref(false)
const festBusy = ref(false)
const exBusy = ref(false)
const festSheet = ref(null) // key of the festival whose details are open
// Festivals can overlap (e.g. National Day and Mid-Autumn): show a card for each one running today.
const fests = computed(() => p.value?.festivals || (p.value?.festival ? [p.value.festival] : []))
const sheetFest = computed(() => fests.value.find((f) => f.key === festSheet.value) || null)
const shownFest = ref(null) // keeps the content in place while the sheet slides closed
watch(sheetFest, (f) => {
  if (f) shownFest.value = f
})
const secretQuote = ref(null)
const warningEgg = ref(null)

let brandTaps = 0
let brandTimer = null
let avatarTaps = 0
let avatarTimer = null

onMounted(() => loadState().catch((e) => toast(e.message, 'error')))

async function tapBrand() {
  brandTaps += 1
  clearTimeout(brandTimer)
  brandTimer = setTimeout(() => { brandTaps = 0 }, 1600)
  if (brandTaps >= 5) {
    brandTaps = 0
    try {
      const res = await api('POST', '/api/easter-eggs/no_logout', {})
      setPlayer(res.player)
      pushEffects(res.effects)
      sfx.easterEgg()
      warningEgg.value = res.story
    } catch {
      /* ignore */
    }
  }
}

async function tapPartner() {
  avatarTaps += 1
  clearTimeout(avatarTimer)
  avatarTimer = setTimeout(() => { avatarTaps = 0 }, 1500)
  if (avatarTaps >= 3) {
    avatarTaps = 0
    try {
      const res = await api('POST', '/api/easter-eggs/partner_chatter', { speaker: p.value?.companion?.key })
      setPlayer(res.player)
      pushEffects(res.effects)
      sfx.easterEgg()
      secretQuote.value = res.quote
    } catch {
      /* ignore */
    }
  }
}

async function claimFestival(key) {
  festBusy.value = true
  try {
    const res = await api('POST', `/api/festivals/${key}/claim`)
    setPlayer(res.player)
    pushEffects(res.effects)
    await loadState()
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    festBusy.value = false
  }
}

async function startNewCycle() {
  if (!window.confirm('确认从第 1 层起始之城镇开启「新艾恩葛朗特 EX」二周目？\n（等级、装备、技能熟练度、称号、编年史与功勋将全部保留）')) return
  exBusy.value = true
  try {
    const { effects, ...state } = await api('POST', '/api/player/new-cycle')
    store.state = state
    pushEffects(effects)
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    exBusy.value = false
  }
}

const groups = computed(() => {
  const goals = s.value?.goals || []
  return [
    { key: 'daily', title: '日常', items: goals.filter((g) => g.kind === 'daily' || g.kind === 'avoid') },
    { key: 'weekly', title: '周常', items: goals.filter((g) => g.kind === 'weekly') },
    { key: 'todo', title: '支线', items: goals.filter((g) => g.kind === 'todo') },
  ].filter((g) => g.items.length)
})
const daily = computed(() => groups.value.find((g) => g.key === 'daily')?.items || [])
const dailyDone = computed(() => daily.value.filter((g) => g.done_today).length)
const log = computed(() => (s.value?.events || []).slice(0, showAllLog.value ? 20 : 5))
const packColors = [
  ['#9a80ff', '#6244d4'],
  ['#5c95ea', '#3a62c0'],
  ['#f0c35e', '#c0841f'],
]
const PARTNER_COLORS = {
  asuna: 'linear-gradient(180deg, #e85d68, #b8333e)',
  klein: 'linear-gradient(180deg, #e08a2a, #b05c12)',
  lisbeth: 'linear-gradient(180deg, #ea739c, #b5456f)',
  agil: 'linear-gradient(180deg, #6c7a8e, #3d4858)',
  argo: 'linear-gradient(180deg, #d39a2c, #8c6218)',
  leone: 'linear-gradient(180deg, #4f78d0, #2c4c96)',
}

// 补签 reminder: shown while yesterday has unticked dailies, until dismissed for that day.
const backfillOpen = ref(false)
const HIDE_KEY = 'lq-backfill-hidden'
const backfillHidden = ref(readHidden())
function readHidden() {
  try {
    return localStorage.getItem(HIDE_KEY)
  } catch {
    return null
  }
}
const showBackfill = computed(() => s.value?.backfill?.missed > 0 && backfillHidden.value !== s.value.backfill.day)
function hideBackfill() {
  backfillHidden.value = s.value.backfill.day
  try {
    localStorage.setItem(HIDE_KEY, backfillHidden.value)
  } catch {
    /* private mode: hidden until reload */
  }
}

async function quickCheck(goal) {
  const done = goal.kind === 'todo' ? goal.done : goal.done_today
  if (done) return (openId.value = goal.id)
  busyId.value = goal.id
  try {
    await checkIn(goal)
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busyId.value = null
  }
}
</script>

<template>
  <div class="page">
    <template v-if="p">
      <header class="top">
        <div class="brand" @click="tapBrand">LIFE <b>QUEST</b><small v-if="p.cycle > 1" class="ex-tag">EX·{{ p.cycle }}</small></div>
        <span class="spacer" />
        <RouterLink to="/shop" class="pill"><img src="/sprites/aincrad/items/col.png" alt="柯尔" class="px-ic" /><CountUp :value="p.coins" :format="fmtNum" /></RouterLink>
        <RouterLink to="/supply" class="pill pk">
          <img :src="p.badges.packs ? '/sprites/aincrad/items/golden-relic-coffer.png' : '/sprites/aincrad/items/black-iron-coffer.png'" alt="秘匣" class="px-ic" />{{ p.badges.packs }}
          <span v-if="p.badges.packs" class="badge">{{ p.badges.packs }}</span>
        </RouterLink>
      </header>

      <!-- character card -->
      <section class="mat">
        <div class="hero linen ink-frame">
          <div class="who">
            <RouterLink to="/bag" class="avatar">
              <PixelSprite :base="p.avatar.base" :rarity="p.avatar.rarity" :seed="p.avatar.seed" :name="p.avatar.name" :size="74" />
            </RouterLink>
            <div class="names">
              <div class="name">{{ p.name }}</div>
              <div class="title">
                <b v-if="p.title">【{{ p.title }}】</b>
                <span>{{ p.title ? '· ' : '' }}{{ p.weapon_role }}</span>
              </div>
              <div class="region">{{ p.region }}</div>
            </div>
            <div class="lv">
              <small>LEVEL</small>
              <b class="num"><CountUp :value="p.level" /></b>
            </div>
          </div>

          <div v-if="p.scene || (p.boss.active && p.boss.sprite) || p.monster" class="stage-banner" :class="{ raiding: p.boss.active }">
            <img v-if="p.scene" :src="p.scene" :alt="p.region" class="stage-bg" />
            <div class="stage-scrim" />
            <div class="stage-meta">
              <span class="stage-tag">{{ p.floor }}F · {{ p.arc || '艾恩葛朗特' }}</span>
              <b>{{ p.boss.active ? p.boss.name : (p.monster ? p.monster.name : p.tagline) }}</b>
            </div>
            <img
              v-if="p.boss.active && p.boss.sprite"
              :src="p.boss.sprite"
              :alt="p.boss.name"
              class="stage-foe boss-foe"
            />
            <img
              v-else-if="!p.boss.active && p.monster?.sprite"
              :src="p.monster.sprite"
              :alt="p.monster.name"
              class="stage-foe"
            />
          </div>
          <div class="bars">
            <div class="br">
              <span class="k">HP</span>
              <div class="bar"><i :style="{ width: (p.hp / p.max_hp) * 100 + '%', background: p.hp / p.max_hp <= 0.25 ? 'var(--red)' : 'linear-gradient(90deg,#3fb873,#6fd39a)' }" /></div>
              <span class="v num"><CountUp :value="p.hp" />/{{ p.max_hp }}</span>
            </div>
            <div class="br">
              <span class="k">EXP</span>
              <div class="bar"><i :style="{ width: (p.exp_into / p.exp_needed) * 100 + '%', background: 'linear-gradient(90deg,#4a78e0,#7ea2f0)' }" /></div>
              <span class="v num"><CountUp :value="p.exp_into" />/{{ p.exp_needed }}</span>
            </div>
            <div v-if="!p.boss.active" class="br">
              <span class="k">{{ p.floor }}F</span>
              <div class="bar"><i :style="{ width: p.exploration + '%', background: 'linear-gradient(90deg,#d9a53a,#f2c45a)' }" /></div>
              <span class="v num">迷宫 <CountUp :value="Math.floor(p.exploration)" />%</span>
            </div>
            <div v-else class="br boss">
              <span class="k">BOSS</span>
              <div class="bar"><i :style="{ width: (p.boss.hp / p.boss.max_hp) * 100 + '%', background: 'linear-gradient(90deg,#e5484d,#ff7b6e)' }" /></div>
              <span class="v num"><CountUp :value="p.boss.hp" :format="fmtNum" /></span>
            </div>
          </div>
          <div class="chips">
            <span v-if="p.grace_days_left" class="chip grace"><Icon name="shield" :size="14" />适应期 · 余 {{ p.grace_days_left }} 日</span>
            <span class="chip" :class="{ gold: p.clear_streak > 0 }"><Icon name="flame" :size="14" />连清 {{ p.clear_streak }} 日</span>
            <span class="chip" :class="{ danger: p.boss.active }">{{ p.boss.active ? '⚔ 王座讨伐' : '领主' }} · {{ p.boss.name }}</span>
            <RouterLink to="/trophies" class="chip">
              <Icon name="trophy" :size="14" />{{ p.trophies.achieved }}/{{ p.trophies.total }}
              <span v-if="p.badges.achievements" class="dot" />
            </RouterLink>
            <RouterLink v-if="p.chronicle" to="/story" class="chip">
              <Icon name="book" :size="14" />编年史 {{ p.chronicle.unlocked }}/{{ p.chronicle.total }}
              <span v-if="p.badges.story" class="dot" />
            </RouterLink>
            <RouterLink v-if="p.sidequests" to="/sidequests" class="chip">
              <Icon name="spark" :size="14" />异闻 {{ p.sidequests.completed }}/{{ p.sidequests.total }}
              <span v-if="p.badges.sidequests" class="dot" />
            </RouterLink>
            <span v-if="p.dual_blades" class="chip dual">⚔ 二刀流</span>
          </div>
        </div>
      </section>

      <!-- 100F Cleared: Ruby Palace Finale & New Cycle EX -->
      <section v-if="p.awaiting_new_cycle" class="ex-banner card">
        <div class="ex-head">
          <span class="ex-pill">AINCRAD 100F CLEARED</span>
          <b>红玉宫终焉攻略完成！</b>
        </div>
        <p>钢铁浮游城已在晚霞中迎来解放。你可以在百层之巅继续日常修行，或保留全部武装与回忆开启新周目。</p>
        <div class="ex-btns">
          <RouterLink to="/story" class="btn small ghost">重温终章</RouterLink>
          <button class="btn small gold" :disabled="exBusy" @click="startNewCycle">开启新艾恩葛朗特 EX</button>
        </div>
      </section>

      <!-- Active real-world / SAO festival banner -->
      <section v-for="f in fests" :key="f.key" class="fest-card card" @click="festSheet = f.key">
        <div class="fest-top">
          <span class="fest-tag">{{ f.tag }}</span>
          <b class="fest-name">{{ f.name }}</b>
          <span class="fest-buff">{{ f.buff_label }}</span>
        </div>
        <p class="fest-quote">「{{ f.quote }}」</p>
        <div class="fest-foot">
          <span class="fest-prog num">{{ f.goal_text }}（{{ f.progress }}/{{ f.target }}）</span>
          <button
            v-if="f.can_claim"
            class="btn small gold"
            :disabled="festBusy"
            @click.stop="claimFestival(f.key)"
          >
            领取褒奖
          </button>
          <span v-else-if="f.claimed" class="fest-got">已领纪念礼</span>
        </div>
      </section>

      <!-- frontline companion -->
      <section v-if="p.companion" class="partner card">
        <span v-if="p.companion.avatar" class="p-av sprite" @click="tapPartner">
          <img :src="p.companion.avatar" :alt="p.companion.name" />
        </span>
        <span v-else class="p-av" :style="{ background: PARTNER_COLORS[p.companion.key] || PARTNER_COLORS.asuna }" @click="tapPartner">
          {{ p.companion.name.slice(0, 1) }}
        </span>
        <div class="p-body">
          <div class="p-head">
            <b>{{ p.companion.name }}</b>
            <span>{{ p.companion.role }}</span>
          </div>
          <p v-if="secretQuote" class="secret-q">{{ secretQuote }}</p>
          <p v-else>「{{ p.companion.quote }}」</p>
        </div>
      </section>

      <section v-if="p.revive_quest" class="revive">
        <img src="/sprites/aincrad/items/healing-crystal.png" alt="回复水晶" class="revive-ic" />
        <div class="spacer">
          <b>复归试炼</b>
          <div class="small">连续 {{ p.revive_quest.need }} 日肃清日常委托以恢复满额 HP</div>
        </div>
        <b class="num big">{{ p.revive_quest.progress }}/{{ p.revive_quest.need }}</b>
      </section>

      <!-- loot coffers bar -->
      <RouterLink to="/supply" class="supply dark-bar">
        <div class="stack">
          <span v-for="(c, i) in packColors" :key="i" :style="{ background: `linear-gradient(165deg, ${c[0]}, ${c[1]})`, left: i * 18 + 'px', opacity: p.badges.packs > i ? 1 : 0.25 }" />
        </div>
        <div class="txt">
          <b>战利品库</b>
          <span v-if="p.badges.packs">{{ p.badges.packs }} 个秘匣待解封</span>
          <span v-else>再达成 {{ p.pack_progress.every - p.pack_progress.value }} 次委托获得黑铁秘匣</span>
        </div>
        <span class="go"><Icon name="right" :size="22" :stroke="2.6" /></span>
      </RouterLink>

      <!-- quests -->
      <div class="section-title">
        <h2>今日委托</h2>
        <span class="right num">{{ dailyDone }} / {{ daily.length }}　<RouterLink to="/quests">委托板</RouterLink></span>
      </div>
      <div v-if="showBackfill" class="backfill-tip">
        <Icon name="clock" :size="18" :stroke="2.4" />
        <span class="spacer">昨天（{{ fmtDay(s.backfill.day) }}）还有 <b class="num">{{ s.backfill.missed }}</b> 项日常没打卡</span>
        <button class="btn small gold" @click="backfillOpen = true">补签</button>
        <button class="x" aria-label="今天不再提示" @click="hideBackfill"><Icon name="close" :size="16" :stroke="2.6" /></button>
      </div>
      <section class="card quests">
        <div v-if="!groups.length" class="empty">
          尚无待执行的委托
          <div style="margin-top: 12px"><RouterLink to="/quests" class="btn small">前往委托板</RouterLink></div>
        </div>
        <template v-for="g in groups" :key="g.key">
          <div v-if="groups.length > 1" class="gtitle">{{ g.title }}</div>
          <div class="list">
            <QuestRow v-for="goal in g.items" :key="goal.id" :goal="goal" :busy="busyId === goal.id" @check="quickCheck(goal)" @open="openId = goal.id" />
          </div>
        </template>
      </section>

      <!-- log -->
      <div class="section-title">
        <h2>征战纪要</h2>
      </div>
      <section class="card">
        <div v-if="!log.length" class="empty">暂无纪要</div>
        <ul class="log">
          <li v-for="e in log" :key="e.id">
            <span class="ic" :style="{ background: (EVENT_STYLE[e.kind] || EVENT_STYLE.system).color }">
              <Icon :name="(EVENT_STYLE[e.kind] || EVENT_STYLE.system).icon" :size="13" :stroke="2.4" />
            </span>
            <span class="txt">{{ e.text }}</span>
            <span class="time num">{{ e.day === s.today ? fmtTime(e.time) : fmtDay(e.day) }}</span>
          </li>
        </ul>
        <button v-if="(s.events || []).length > 5" class="more" @click="showAllLog = !showAllLog">
          {{ showAllLog ? '收起' : '展开更早纪要' }}
        </button>
      </section>
    </template>
    <div v-else class="empty">加载中…</div>

    <QuestSheet :goal-id="openId" @close="openId = null" />
    <BackfillSheet :open="backfillOpen" @close="backfillOpen = false" />

    <Sheet :open="!!sheetFest" :title="shownFest ? `${shownFest.tag} · ${shownFest.name}` : ''" @close="festSheet = null">
      <div v-if="shownFest" class="fest-detail">
        <div class="fd-buff">活动加成：<b>{{ shownFest.buff_label }}</b></div>
        <p class="fd-story">{{ shownFest.story }}</p>
        <div class="fd-meta">时间：{{ shownFest.start }} ～ {{ shownFest.end }} · 进度 {{ shownFest.progress }}/{{ shownFest.target }}</div>
        <button
          v-if="shownFest.can_claim"
          class="btn gold block"
          style="margin-top: 12px"
          :disabled="festBusy"
          @click="claimFestival(shownFest.key)"
        >
          领取节日纪念褒奖
        </button>
      </div>
    </Sheet>

    <div v-if="warningEgg" class="sao-warn" @click="warningEgg = null">
      <div class="sao-warn-box">
        <div class="sw-head">WARNING · SYSTEM ALERT</div>
        <p>{{ warningEgg }}</p>
        <small>轻触关闭</small>
      </div>
    </div>
  </div>
</template>

<style scoped>
.top {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 4px 0 16px;
}

.px-ic {
  width: 20px;
  height: 20px;
  object-fit: contain;
  image-rendering: pixelated;
}

.stage-banner {
  position: relative;
  height: 112px;
  margin-top: 14px;
  border: 2.5px solid var(--ink);
  border-radius: 14px;
  overflow: hidden;
  background: linear-gradient(135deg, #2b2457, #4a3f7a);
  display: flex;
  align-items: flex-end;
}

.stage-banner.raiding {
  border-color: var(--red);
  box-shadow: 0 0 0 2px rgba(229, 72, 77, 0.25);
}

.stage-bg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  image-rendering: pixelated;
}

.stage-scrim {
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, rgba(22, 18, 34, 0.78) 0%, rgba(22, 18, 34, 0.28) 58%, rgba(22, 18, 34, 0.12) 100%);
}

.stage-meta {
  position: relative;
  z-index: 2;
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  color: #fff;
  text-shadow: 0 1px 3px rgba(0, 0, 0, 0.7);
}

.stage-tag {
  font-size: 10.5px;
  font-weight: 900;
  letter-spacing: 0.16em;
  color: var(--gold-2);
}

.stage-meta b {
  font-size: 14.5px;
  font-weight: 900;
}

.stage-foe {
  position: absolute;
  right: 10px;
  bottom: 2px;
  z-index: 2;
  width: 82px;
  height: 82px;
  object-fit: contain;
  image-rendering: pixelated;
  filter: drop-shadow(0 3px 6px rgba(0, 0, 0, 0.45));
}

.stage-foe.boss-foe {
  width: 104px;
  height: 104px;
  right: 6px;
  bottom: 0;
  filter: drop-shadow(0 0 10px rgba(229, 72, 77, 0.7));
}

.revive-ic {
  flex: none;
  width: 28px;
  height: 28px;
  object-fit: contain;
  image-rendering: pixelated;
}

.hero {
  padding: 16px 16px 14px;
}

.who {
  display: flex;
  align-items: center;
  gap: 14px;
}

.avatar {
  flex: none;
  width: 86px;
  height: 86px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2.5px solid var(--ink);
  border-radius: 16px;
  background: linear-gradient(180deg, #bfe3ff 0 58%, #8fd18a 58%);
  box-shadow: inset 0 -4px 0 rgba(0, 0, 0, 0.08);
}

.names {
  flex: 1;
  min-width: 0;
}

.name {
  font-size: 25px;
  font-weight: 900;
  line-height: 1.15;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.title {
  margin-top: 2px;
  font-size: 13px;
  color: var(--muted);
  font-weight: 700;
}

.title b {
  color: var(--gold);
  font-weight: 900;
}

.region {
  margin-top: 2px;
  font-size: 11.5px;
  font-weight: 800;
  color: var(--ink-2);
  opacity: 0.8;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.lv {
  align-self: flex-start;
  text-align: right;
}

.lv small {
  display: block;
  font-size: 11px;
  font-weight: 900;
  letter-spacing: 0.35em;
  color: var(--muted);
}

.lv b {
  display: block;
  font-size: 50px;
  font-weight: 900;
  line-height: 1;
  padding-bottom: 4px;
  border-bottom: 2px dotted var(--line-strong);
}

.bars {
  display: grid;
  gap: 9px;
  margin: 16px 0 14px;
}

.br {
  display: grid;
  grid-template-columns: 44px 1fr auto;
  align-items: center;
  gap: 10px;
}

.k {
  font-size: 12px;
  font-weight: 900;
  letter-spacing: 0.2em;
  color: var(--muted);
}

.boss .k {
  color: var(--red);
}

.v {
  min-width: 76px;
  text-align: right;
  font-size: 14px;
  font-weight: 900;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.chips a {
  text-decoration: none;
  position: relative;
}

.chip.grace {
  border-color: #b9dcc8;
  background: #eaf6ef;
  color: #23794d;
}

.chip.danger {
  border-color: #f2b8b9;
  background: #fff1f1;
  color: var(--red);
}

.chip .dot {
  position: absolute;
  top: -3px;
  right: -3px;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--red);
  border: 2px solid var(--linen);
}

.partner {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-top: 12px;
  padding: 12px 14px;
}

.p-av {
  flex: none;
  width: 52px;
  height: 52px;
  border-radius: 13px;
  border: 2px solid var(--ink);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 18px;
  font-weight: 900;
  box-shadow: inset 0 -2px 0 rgba(0, 0, 0, 0.18);
  overflow: hidden;
}

.p-av.sprite {
  background: var(--paper-2);
  box-shadow: inset 0 -3px 0 rgba(0, 0, 0, 0.06);
}

.p-av img {
  width: 48px;
  height: 48px;
  object-fit: contain;
  image-rendering: pixelated;
}

.p-body {
  flex: 1;
  min-width: 0;
}

.p-head {
  display: flex;
  align-items: baseline;
  gap: 7px;
}

.p-head b {
  font-size: 14px;
  font-weight: 900;
}

.p-head span {
  font-size: 11px;
  font-weight: 700;
  color: var(--muted);
}

.p-body p {
  margin: 3px 0 0;
  font-size: 13px;
  line-height: 1.45;
  color: var(--ink-2);
  font-weight: 600;
}

.revive {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
  padding: 12px 16px;
  border-radius: 16px;
  border: 2px solid #f2b8b9;
  background: #fff4f2;
  color: var(--red);
}

.revive b {
  color: var(--ink);
}

.revive .small {
  font-size: 12px;
  color: var(--muted);
}

.revive .big {
  font-size: 20px;
}

.supply {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 14px;
  padding: 14px 14px 14px 16px;
  text-decoration: none;
}

.stack {
  position: relative;
  flex: none;
  width: 76px;
  height: 56px;
}

.stack span {
  position: absolute;
  top: 0;
  width: 38px;
  height: 56px;
  border-radius: 6px;
  border: 2px solid #fff;
  box-shadow: 2px 0 6px rgba(0, 0, 0, 0.3);
}

.txt {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.txt b {
  font-size: 18px;
  font-weight: 900;
  letter-spacing: 0.2em;
}

.txt span {
  font-size: 13px;
  color: #c9c2da;
}

.go {
  flex: none;
  width: 50px;
  height: 50px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(180deg, #ecc069, var(--gold));
  color: var(--ink);
}

.quests {
  padding: 4px 16px;
}

.backfill-tip {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
  padding: 8px 6px 8px 14px;
  border: 1.5px solid #e6cf9f;
  border-radius: 16px;
  background: var(--gold-soft);
  color: #5b3d0c;
  font-size: 13px;
  font-weight: 700;
  line-height: 1.4;
}

.backfill-tip .x {
  flex: none;
  width: 32px;
  height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: none;
  color: #8a6a2c;
}

.gtitle {
  margin-top: 10px;
  font-size: 11px;
  font-weight: 900;
  letter-spacing: 0.35em;
  color: var(--gold);
}

.log {
  margin: 0;
  padding: 0;
  list-style: none;
}

.log li {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 8px 0;
  font-size: 13px;
  line-height: 1.5;
}

.log li + li {
  border-top: 1.5px dashed var(--line);
}

.log .ic {
  flex: none;
  width: 22px;
  height: 22px;
  margin-top: 1px;
  border-radius: 7px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

.log .txt {
  flex: 1;
  display: block;
  font-size: 13px;
  color: var(--ink-2);
}

.time {
  flex: none;
  font-size: 11px;
  font-weight: 700;
  color: var(--muted);
}

.more {
  display: block;
  margin: 6px auto 0;
  border: none;
  background: none;
  color: var(--ink);
  font-size: 13px;
  font-weight: 800;
}

.ex-tag {
  margin-left: 6px;
  padding: 1px 6px;
  border-radius: 6px;
  background: var(--gold-soft);
  color: #8a5a0c;
  font-size: 10px;
  font-weight: 900;
  vertical-align: middle;
}

.chip.dual {
  background: linear-gradient(90deg, #e0f5ff, #ede2ff);
  border-color: #9e82f0;
  color: #4b2fa8;
}

.ex-banner {
  margin-top: 12px;
  padding: 14px;
  border-color: #d9a53a;
  background: linear-gradient(135deg, #fff8e6, #fff2f0);
}

.ex-head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.ex-pill {
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--ink);
  color: var(--gold-2);
  font-size: 10px;
  font-weight: 900;
  letter-spacing: 0.16em;
}

.ex-banner p {
  margin: 6px 0 10px;
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--ink-2);
}

.ex-btns {
  display: flex;
  gap: 8px;
}

.fest-card {
  margin-top: 12px;
  padding: 12px 14px;
  border-color: #e6c677;
  background: linear-gradient(135deg, #fffaf0, #fdf4dd);
  cursor: pointer;
}

.fest-top {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.fest-tag {
  padding: 1px 7px;
  border-radius: 999px;
  background: var(--gold);
  color: #fff;
  font-size: 11px;
  font-weight: 900;
}

.fest-name {
  font-size: 14px;
  font-weight: 900;
}

.fest-buff {
  margin-left: auto;
  font-size: 11px;
  font-weight: 800;
  color: #8a5a0c;
}

.fest-quote {
  margin: 6px 0 8px;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--ink-2);
}

.fest-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.fest-prog {
  font-size: 11.5px;
  font-weight: 700;
  color: var(--muted);
}

.fest-got {
  font-size: 11.5px;
  font-weight: 800;
  color: var(--green);
}

.secret-q {
  color: var(--purple);
  font-weight: 700;
}

.fest-detail .fd-buff {
  padding: 8px 12px;
  border-radius: 10px;
  background: var(--gold-soft);
  color: #8a5a0c;
  font-size: 13px;
  margin-bottom: 10px;
}

.fest-detail .fd-story {
  font-size: 14px;
  line-height: 1.75;
  white-space: pre-line;
  margin: 0 0 10px;
}

.fest-detail .fd-meta {
  font-size: 12px;
  color: var(--muted);
}

.sao-warn {
  position: fixed;
  inset: 0;
  z-index: 90;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: rgba(20, 6, 12, 0.72);
}

.sao-warn-box {
  width: 100%;
  max-width: 340px;
  padding: 22px 20px;
  border-radius: 14px;
  border: 2.5px solid #ff5a65;
  background: linear-gradient(180deg, #3b0d14, #21070c);
  color: #ffe8ea;
  text-align: center;
  box-shadow: 0 0 36px rgba(255, 64, 80, 0.5);
}

.sw-head {
  font-size: 12px;
  font-weight: 900;
  letter-spacing: 0.35em;
  color: #ff7b84;
  margin-bottom: 10px;
}

.sao-warn-box p {
  margin: 0 0 12px;
  font-size: 14px;
  line-height: 1.7;
  font-weight: 700;
}

.sao-warn-box small {
  font-size: 11px;
  opacity: 0.7;
}
</style>
