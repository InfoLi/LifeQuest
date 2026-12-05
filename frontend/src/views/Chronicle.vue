<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'
import { pushEffects, setPlayer, toast } from '../store'
import Icon from '../components/Icon.vue'
import Sheet from '../components/Sheet.vue'

const route = useRoute()
const data = ref(null)
const festData = ref(null)
const showFests = ref(false)
const festBusy = ref(false)
const arc = ref('unlocked')
const reading = ref(null)

async function load() {
  try {
    const [st, fs] = await Promise.all([api('GET', '/api/story'), api('GET', '/api/festivals')])
    data.value = st
    festData.value = fs
    if (route.query.tab === 'festivals') showFests.value = true
  } catch (e) {
    toast(e.message, 'error')
  }
}
onMounted(load)

async function claimFestival(key) {
  festBusy.value = true
  try {
    const res = await api('POST', `/api/festivals/${key}/claim`)
    const { effects, player, ...rest } = res
    festData.value = rest
    setPlayer(player)
    pushEffects(effects)
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    festBusy.value = false
  }
}

const allChapters = computed(() => data.value?.chapters || [])
const shown = computed(() => {
  if (!data.value) return []
  if (arc.value === 'unlocked') {
    const cur = data.value.current_floor || 1
    return allChapters.value.filter((c) => c.unlocked || c.floor === cur)
  }
  return allChapters.value.filter((c) => c.arc === arc.value)
})

async function openChapter(ch) {
  if (!ch.unlocked) return
  reading.value = ch
  if (ch.unread) {
    try {
      const { player, ...rest } = await api('POST', '/api/story/read', { key: ch.key })
      data.value = rest
      setPlayer(player)
    } catch {
      // ignore read-state failure
    }
  }
}

async function readAll() {
  try {
    const { player, ...rest } = await api('POST', '/api/story/read', { key: 'all' })
    data.value = rest
    setPlayer(player)
  } catch (e) {
    toast(e.message, 'error')
  }
}
</script>

<template>
  <div class="page">
    <header class="page-head">
      <button class="back" aria-label="返回" @click="$router.back()"><Icon name="left" :size="24" :stroke="2.4" /></button>
      <div>
        <div class="sub">AINCRAD CHRONICLE</div>
        <h1>攻略编年史</h1>
      </div>
      <span class="spacer" />
      <button v-if="festData" class="btn small ghost" @click="showFests = true">历法</button>
      <RouterLink to="/sidequests" class="btn small">异闻</RouterLink>
    </header>

    <template v-if="data">
      <section class="mat">
        <div class="sum linen ink-frame">
          <div class="hero-sp">
            <img src="/sprites/aincrad/kirito.png" alt="桐人" />
          </div>
          <div class="spacer">
            <div class="big num">{{ data.unlocked }}<small> / {{ data.total }}</small></div>
            <div class="bar"><i :style="{ width: (data.unlocked / data.total) * 100 + '%', background: 'linear-gradient(90deg,#9a80ff,#6244d4)' }" /></div>
          </div>
          <button v-if="data.unread" class="btn small ghost" @click="readAll">全部已读</button>
        </div>
      </section>

      <div class="arcs">
        <button :class="{ on: arc === 'unlocked' }" @click="arc = 'unlocked'">
          已解锁
          <i v-if="data.unread" class="dot-tab" />
        </button>
        <button v-for="a in data.arcs" :key="a" :class="{ on: arc === a }" @click="arc = a">
          {{ a }}
          <i v-if="allChapters.some((c) => c.arc === a && c.unread)" class="dot-tab" />
        </button>
      </div>

      <section class="card list ch-list">
        <button
          v-for="ch in shown"
          :key="ch.key"
          type="button"
          class="ch"
          :class="{ locked: !ch.unlocked }"
          :disabled="!ch.unlocked"
          @click="openChapter(ch)"
        >
          <div class="badge-ic">
            <Icon :name="ch.unlocked ? 'book' : 'lock'" :size="20" :stroke="2" />
          </div>
          <div class="body">
            <div class="row">
              <span class="tag">{{ ch.chapter }}</span>
              <b class="nm">{{ ch.title }}</b>
              <i v-if="ch.unread" class="dot" />
            </div>
            <div class="loc">{{ ch.location }}</div>
          </div>
          <Icon v-if="ch.unlocked" name="right" :size="18" :stroke="2.2" class="arr" />
        </button>
      </section>
    </template>
    <div v-else class="empty">加载中…</div>

    <Sheet :open="!!reading" :title="reading ? `${reading.chapter} · ${reading.title}` : ''" @close="reading = null">
      <div v-if="reading" class="reader">
        <div v-if="reading.scene || reading.boss_sprite" class="r-scene">
          <img v-if="reading.scene" :src="reading.scene" :alt="reading.location" class="r-bg" />
          <img v-if="reading.boss_sprite" :src="reading.boss_sprite" :alt="reading.title" class="r-boss" />
        </div>
        <div class="rloc">{{ reading.arc }} · {{ reading.location }}</div>
        <div v-if="reading.cameo" class="cameo">
          <img :src="reading.cameo.avatar" :alt="reading.cameo.name" />
          <div>
            <b>{{ reading.cameo.name }}</b>
            <span>{{ reading.cameo.role }}</span>
          </div>
        </div>
        <div class="rbody">{{ reading.body }}</div>
        <blockquote v-if="reading.habit_line" class="quote">「{{ reading.habit_line }}」</blockquote>
      </div>
    </Sheet>

    <Sheet :open="showFests && !!festData" :title="festData ? `艾恩葛朗特历法 · ${festData.year}` : ''" @close="showFests = false">
      <div v-if="festData" class="fest-list">
        <div v-for="f in festData.festivals" :key="f.key" class="fest-row" :class="f.status">
          <div class="fr-head">
            <span class="fr-tag">{{ f.tag }}</span>
            <b>{{ f.name }}</b>
            <span v-if="f.status === 'active'" class="fr-st on">进行中</span>
            <span v-else-if="f.status === 'upcoming'" class="fr-st">还有 {{ f.days_until }} 天</span>
            <span v-else class="fr-st past">{{ f.claimed ? '已参加' : '已过' }}</span>
          </div>
          <div class="fr-meta">{{ f.start }} ～ {{ f.end }} · {{ f.buff_label }}</div>
          <p class="fr-story">{{ f.story }}</p>
          <div v-if="f.status === 'active'" class="fr-act">
            <span class="num">{{ f.goal_text }}（{{ f.progress }}/{{ f.target }}）</span>
            <button v-if="f.can_claim" class="btn small gold" :disabled="festBusy" @click="claimFestival(f.key)">领取褒奖</button>
          </div>
        </div>
      </div>
    </Sheet>
  </div>
</template>

<style scoped>
.sum {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
}

.hero-sp {
  flex: none;
  width: 64px;
  height: 64px;
  border-radius: 16px;
  border: 2.5px solid var(--ink);
  background: var(--paper-2);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.hero-sp img {
  width: 58px;
  height: 58px;
  object-fit: contain;
  image-rendering: pixelated;
}

.big {
  font-size: 30px;
  font-weight: 900;
  line-height: 1.1;
  margin-bottom: 6px;
}

.big small {
  font-size: 16px;
  color: var(--muted);
}

.arcs {
  display: flex;
  gap: 6px;
  margin: 16px 0 12px;
  overflow-x: auto;
}

.arcs button {
  position: relative;
  flex: none;
  height: 34px;
  padding: 0 14px;
  border-radius: 999px;
  border: 1.5px solid var(--line);
  background: #fff;
  font-size: 13px;
  font-weight: 800;
}

.arcs button.on {
  background: var(--ink);
  border-color: var(--ink);
  color: #fff;
}

.dot-tab {
  position: absolute;
  top: -2px;
  right: -2px;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--red);
}

.ch-list {
  padding: 2px 14px;
}

.ch {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 13px 0;
  border: none;
  background: none;
  text-align: left;
  color: var(--ink);
}

.ch:not(:disabled) {
  cursor: pointer;
}

.badge-ic {
  flex: none;
  width: 42px;
  height: 42px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(180deg, #2b2457, #6a55c2);
  color: #fff;
}

.locked .badge-ic {
  background: #ece6da;
  color: #b8ad99;
}

.locked .nm {
  color: var(--muted);
}

.body {
  flex: 1;
  min-width: 0;
}

.tag {
  flex: none;
  padding: 1px 7px;
  border-radius: 6px;
  background: var(--paper-2);
  color: var(--purple);
  font-size: 11px;
  font-weight: 900;
}

.locked .tag {
  color: var(--muted);
}

.nm {
  font-size: 15.5px;
  font-weight: 900;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dot {
  flex: none;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--red);
}

.loc {
  margin-top: 3px;
  font-size: 12px;
  color: var(--muted);
}

.arr {
  color: var(--muted);
}

.reader {
  padding-bottom: 8px;
}

.r-scene {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  margin-bottom: 12px;
  border-radius: 14px;
  border: 2.5px solid var(--ink);
  overflow: hidden;
  background: linear-gradient(135deg, #2b2457, #4a3f7a);
}

.r-bg {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  image-rendering: pixelated;
}

.r-boss {
  position: absolute;
  right: 12px;
  bottom: 4px;
  width: 112px;
  height: 112px;
  object-fit: contain;
  image-rendering: pixelated;
  filter: drop-shadow(0 4px 10px rgba(0, 0, 0, 0.55));
}

.cameo {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
  padding: 8px 12px;
  border-radius: 12px;
  border: 1.5px solid var(--line);
  background: var(--paper-2);
}

.cameo img {
  width: 44px;
  height: 44px;
  object-fit: contain;
  image-rendering: pixelated;
}

.cameo b {
  display: block;
  font-size: 13.5px;
  font-weight: 900;
}

.cameo span {
  display: block;
  font-size: 11.5px;
  color: var(--muted);
  font-weight: 700;
}

.rloc {
  margin-bottom: 14px;
  font-size: 12.5px;
  font-weight: 800;
  letter-spacing: 0.08em;
  color: var(--gold);
}

.rbody {
  padding: 16px;
  border-radius: 14px;
  background: #fff;
  border: 1.5px solid var(--line);
  font-size: 14.5px;
  line-height: 1.85;
  color: var(--ink);
  white-space: pre-line;
}

.quote {
  margin: 12px 0 0;
  padding: 10px 14px;
  border-radius: 12px;
  border-left: 3px solid var(--gold);
  background: var(--paper-2);
  font-size: 13px;
  font-weight: 700;
  color: var(--ink-2);
}

.fest-list {
  display: grid;
  gap: 10px;
}

.fest-row {
  padding: 12px 14px;
  border-radius: 14px;
  border: 1.5px solid var(--line);
  background: #fff;
}

.fest-row.active {
  border-color: #d9a53a;
  background: #fffaf0;
}

.fest-row.past {
  opacity: 0.7;
}

.fr-head {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.fr-tag {
  padding: 1px 7px;
  border-radius: 999px;
  background: var(--ink);
  color: var(--gold-2);
  font-size: 10.5px;
  font-weight: 800;
}

.fr-st {
  margin-left: auto;
  font-size: 11px;
  font-weight: 800;
  color: var(--purple);
}

.fr-st.on {
  color: #b07a1e;
}

.fr-st.past {
  color: var(--muted);
}

.fr-meta {
  font-size: 11.5px;
  font-weight: 700;
  color: var(--muted);
  margin: 4px 0 6px;
}

.fr-story {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--ink-2);
  white-space: pre-line;
}

.fr-act {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 8px;
  font-size: 12px;
  font-weight: 700;
}
</style>
