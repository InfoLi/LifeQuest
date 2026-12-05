<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'
import { fmtDay } from '../constants'
import { pushEffects, setPlayer, toast } from '../store'
import Icon from '../components/Icon.vue'
import Sheet from '../components/Sheet.vue'

const data = ref(null)
const tab = ref('active') // active | all | done
const reading = ref(null)
const busyKey = ref(null)

async function load() {
  try {
    data.value = await api('GET', '/api/sidequests')
  } catch (e) {
    toast(e.message, 'error')
  }
}
onMounted(load)

const quests = computed(() => data.value?.quests || [])
const shown = computed(() => {
  if (tab.value === 'done') return quests.value.filter((q) => q.completed)
  if (tab.value === 'active') return quests.value.filter((q) => q.unlocked && !q.completed)
  return quests.value
})

async function advance(q) {
  busyKey.value = q.key
  try {
    const res = await api('POST', `/api/sidequests/${q.key}/advance`)
    const { result, effects, player, ...rest } = res
    data.value = rest
    setPlayer(player)
    pushEffects(effects)
    const updated = (rest.quests || []).find((x) => x.key === q.key)
    if (updated) reading.value = updated
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busyKey.value = null
  }
}

function openQuest(q) {
  if (!q.unlocked) return
  reading.value = q
}
</script>

<template>
  <div class="page">
    <header class="page-head">
      <button class="back" aria-label="返回" @click="$router.back()"><Icon name="left" :size="24" :stroke="2.4" /></button>
      <div>
        <div class="sub">SIDE STORIES</div>
        <h1>艾恩葛朗特异闻录</h1>
      </div>
    </header>

    <template v-if="data">
      <section class="mat">
        <div class="sum linen ink-frame">
          <div class="hero-sp">
            <img src="/sprites/aincrad/argo.png" alt="阿尔戈" />
          </div>
          <div class="spacer">
            <div class="big num">{{ data.completed }}<small> / {{ data.total }}</small></div>
            <div class="bar"><i :style="{ width: (data.completed / data.total) * 100 + '%', background: 'linear-gradient(90deg,#f0c35e,#d9a53a)' }" /></div>
          </div>
          <span v-if="data.ready" class="chip gold">可推进 {{ data.ready }}</span>
        </div>
      </section>

      <div class="tabs">
        <button :class="{ on: tab === 'active' }" @click="tab = 'active'">
          进行中
          <i v-if="data.ready" class="dot-tab" />
        </button>
        <button :class="{ on: tab === 'all' }" @click="tab = 'all'">全部异闻</button>
        <button :class="{ on: tab === 'done' }" @click="tab = 'done'">已完结</button>
      </div>

      <section v-if="shown.length" class="sq-list stagger">
        <article
          v-for="q in shown"
          :key="q.key"
          class="card sq"
          :class="{ locked: !q.unlocked, done: q.completed, ready: q.can_advance }"
          @click="openQuest(q)"
        >
          <div class="sq-top">
            <div class="sq-av" :class="{ lock: !q.unlocked }">
              <img v-if="q.avatar" :src="q.avatar" :alt="q.npc_name" />
              <Icon v-else name="lock" :size="22" />
            </div>
            <div class="sq-info">
              <div class="sq-row">
                <b class="sq-title">{{ q.title }}</b>
                <span v-if="q.completed" class="tag done">已完结</span>
                <span v-else-if="q.can_advance" class="tag ready">可推进</span>
                <span v-else-if="q.unlocked" class="tag prog">{{ q.stage_index }}/{{ q.stage_total }}</span>
                <span v-else class="tag">{{ q.unlock_floor }}F 解锁</span>
              </div>
              <div class="sq-sub">{{ q.subtitle }}</div>
              <p class="sq-desc">{{ q.summary }}</p>
            </div>
          </div>

          <div v-if="q.unlocked && q.current_stage" class="sq-stage">
            <div class="st-head">
              <b>{{ q.current_stage.title }}</b>
              <span class="num">{{ q.current_stage.progress }}/{{ q.current_stage.target }}</span>
            </div>
            <div class="st-goal">{{ q.current_stage.goal_text }}</div>
            <div class="bar"><i :style="{ width: Math.min(100, (q.current_stage.progress / q.current_stage.target) * 100) + '%', background: q.can_advance ? 'linear-gradient(90deg,#f0c35e,#d9a53a)' : 'linear-gradient(90deg,#9a80ff,#6244d4)' }" /></div>
          </div>

          <div v-if="q.unlocked" class="sq-foot">
            <div v-if="q.reward_preview" class="rw">
              <span v-if="q.reward_preview.item_name" class="rwi item">⚔ {{ q.reward_preview.item_name }}（{{ q.reward_preview.item_rarity }}）</span>
              <span v-if="q.reward_preview.coins" class="rwi">{{ q.reward_preview.coins }} 柯尔</span>
              <span v-if="q.reward_preview.title" class="rwi">【{{ q.reward_preview.title }}】</span>
            </div>
            <button
              v-if="q.can_advance"
              class="btn small gold"
              :disabled="busyKey === q.key"
              @click.stop="advance(q)"
            >
              {{ q.stage_index + 1 >= q.stage_total ? '完结并领奖' : '推进剧情' }}
            </button>
            <span v-else-if="q.completed" class="muted tiny">{{ fmtDay(q.completed_day) }} 完结</span>
          </div>
        </article>
      </section>
      <div v-else class="empty">当前分类暂无异闻</div>
    </template>
    <div v-else class="empty">加载中…</div>

    <Sheet :open="!!reading" :title="reading ? reading.title : ''" @close="reading = null">
      <div v-if="reading" class="reader">
        <div v-if="reading.scene" class="r-scene">
          <img :src="reading.scene" :alt="reading.title" />
        </div>
        <div class="rloc">{{ reading.subtitle }} · {{ reading.npc_name }}</div>

        <div v-if="!reading.unlocked_stories.length" class="empty" style="padding: 16px 0">
          达成当前阶段委托后，点击「推进剧情」即可展开第一幕故事。
        </div>
        <div v-for="(s, idx) in reading.unlocked_stories" :key="idx" class="chapter-box">
          <h4>{{ s.title }}</h4>
          <p>{{ s.story }}</p>
        </div>

        <div v-if="reading.current_stage" class="next-box">
          <div class="st-head">
            <b>当前目标 · {{ reading.current_stage.title }}</b>
            <span class="num">{{ reading.current_stage.progress }}/{{ reading.current_stage.target }}</span>
          </div>
          <div class="st-goal">{{ reading.current_stage.goal_text }}</div>
          <button
            v-if="reading.can_advance"
            class="btn gold block"
            style="margin-top: 10px"
            :disabled="busyKey === reading.key"
            @click="advance(reading)"
          >
            {{ reading.stage_index + 1 >= reading.stage_total ? '完结异闻并领取传说传承' : '推进至下一幕' }}
          </button>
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
  width: 60px;
  height: 60px;
  border-radius: 16px;
  border: 2.5px solid var(--ink);
  background: var(--paper-2);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.hero-sp img {
  width: 56px;
  height: 56px;
  object-fit: contain;
  image-rendering: pixelated;
}

.big {
  font-size: 28px;
  font-weight: 900;
  line-height: 1.1;
  margin-bottom: 6px;
}

.big small {
  font-size: 15px;
  color: var(--muted);
}

.tabs {
  display: flex;
  gap: 6px;
  margin: 16px 0 12px;
}

.tabs button {
  position: relative;
  height: 34px;
  padding: 0 14px;
  border-radius: 999px;
  border: 1.5px solid var(--line);
  background: #fff;
  font-size: 13px;
  font-weight: 800;
}

.tabs button.on {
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

.sq-list {
  display: grid;
  gap: 12px;
}

.sq {
  padding: 14px;
  cursor: pointer;
}

.sq.locked {
  opacity: 0.65;
  cursor: default;
}

.sq.ready {
  border-color: #d9a53a;
  box-shadow: 0 0 0 2px var(--gold-soft);
}

.sq-top {
  display: flex;
  gap: 12px;
}

.sq-av {
  flex: none;
  width: 54px;
  height: 54px;
  border-radius: 14px;
  border: 2px solid var(--ink);
  background: var(--paper-2);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.sq-av.lock {
  background: #e9e3d5;
  color: var(--muted);
  border-color: var(--line-strong);
}

.sq-av img {
  width: 50px;
  height: 50px;
  object-fit: contain;
  image-rendering: pixelated;
}

.sq-info {
  flex: 1;
  min-width: 0;
}

.sq-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.sq-title {
  font-size: 16px;
  font-weight: 900;
}

.sq-sub {
  font-size: 11.5px;
  font-weight: 700;
  color: var(--muted);
  margin-top: 2px;
}

.sq-desc {
  margin: 6px 0 0;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--ink-2);
}

.tag {
  margin-left: auto;
  padding: 1px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 800;
  background: var(--paper-2);
  color: var(--muted);
}

.tag.ready {
  background: var(--gold-soft);
  color: #8a5a0c;
}

.tag.done {
  background: #dcf5e6;
  color: #1f7a4c;
}

.tag.prog {
  background: #ece5ff;
  color: var(--purple);
}

.sq-stage {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1.5px dashed var(--line);
}

.st-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12.5px;
  font-weight: 800;
}

.st-goal {
  font-size: 11.5px;
  color: var(--muted);
  margin: 2px 0 6px;
}

.sq-stage .bar {
  height: 7px;
}

.sq-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 10px;
}

.rw {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.rwi {
  padding: 2px 7px;
  border-radius: 6px;
  background: var(--paper-2);
  font-size: 11px;
  font-weight: 800;
  color: var(--ink-2);
}

.rwi.item {
  background: var(--gold-soft);
  color: #8a5a0c;
}

.tiny {
  font-size: 11.5px;
}

.r-scene {
  border-radius: 14px;
  overflow: hidden;
  border: 2px solid var(--ink);
  aspect-ratio: 16 / 9;
  margin-bottom: 10px;
}

.r-scene img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  image-rendering: pixelated;
}

.rloc {
  font-size: 12px;
  font-weight: 800;
  color: var(--muted);
  margin-bottom: 12px;
}

.chapter-box {
  padding: 12px 14px;
  border-radius: 14px;
  background: var(--paper-2);
  margin-bottom: 10px;
}

.chapter-box h4 {
  margin: 0 0 6px;
  font-size: 14px;
  font-weight: 900;
  color: var(--purple);
}

.chapter-box p {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.75;
  white-space: pre-line;
  color: var(--ink);
}

.next-box {
  margin-top: 12px;
  padding: 12px 14px;
  border-radius: 14px;
  border: 1.5px solid #e5d4a6;
  background: #fdf8ea;
}
</style>
