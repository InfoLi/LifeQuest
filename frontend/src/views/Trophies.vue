<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'
import { fmtDay } from '../constants'
import { pushEffects, setPlayer, toast } from '../store'
import Icon from '../components/Icon.vue'

const data = ref(null)
const cat = ref('all')
const busy = ref(false)

async function load() {
  try {
    data.value = await api('GET', '/api/achievements')
  } catch (e) {
    toast(e.message, 'error')
  }
}
onMounted(load)

const all = computed(() => data.value?.achievements || [])
const achieved = computed(() => all.value.filter((a) => a.achieved).length)
const claimable = computed(() => all.value.filter((a) => a.achieved && !a.claimed))
const list = computed(() => {
  const rows = cat.value === 'all' ? all.value : all.value.filter((a) => a.cat === cat.value)
  const rank = (a) => (a.achieved && !a.claimed ? 0 : !a.achieved ? 1 : 2)
  return [...rows].sort((a, b) => rank(a) - rank(b) || (rank(a) === 1 ? b.progress / b.target - a.progress / a.target : 0))
})

async function claim(keys) {
  busy.value = true
  const effects = []
  try {
    let res
    for (const key of keys) {
      res = await api('POST', `/api/achievements/${key}/claim`)
      effects.push(...res.effects)
    }
    if (res) {
      const { player, effects: _e, ...rest } = res
      data.value = rest
      setPlayer(player)
    }
    const coins = effects.filter((e) => e.type === 'coins').reduce((n, e) => n + e.amount, 0)
    pushEffects([...(coins ? [{ type: 'coins', amount: coins }] : []), ...effects.filter((e) => e.type !== 'coins')])
  } catch (e) {
    toast(e.message, 'error')
    load()
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="page">
    <header class="page-head">
      <button class="back" aria-label="返回" @click="$router.back()"><Icon name="left" :size="24" :stroke="2.4" /></button>
      <div>
        <div class="sub">COMMENDATIONS</div>
        <h1>攻略功勋</h1>
      </div>
    </header>

    <template v-if="data">
      <section class="mat">
        <div class="sum linen ink-frame">
          <div class="cup"><Icon name="trophy" :size="34" :stroke="1.8" /></div>
          <div class="spacer">
            <div class="big num">{{ achieved }}<small> / {{ all.length }}</small></div>
            <div class="bar"><i :style="{ width: (achieved / all.length) * 100 + '%', background: 'linear-gradient(90deg,#d9a53a,#f2c45a)' }" /></div>
          </div>
          <button v-if="claimable.length" class="btn small gold" :disabled="busy" @click="claim(claimable.map((a) => a.key))">
            一键领取 {{ claimable.length }}
          </button>
        </div>
      </section>

      <div class="cats">
        <button :class="{ on: cat === 'all' }" @click="cat = 'all'">全部</button>
        <button v-for="(name, key) in data.categories" :key="key" :class="{ on: cat === key }" @click="cat = key">
          {{ name }}
          <i v-if="all.some((a) => a.cat === key && a.achieved && !a.claimed)" class="dot" />
        </button>
        <button v-if="data.easter_eggs" :class="{ on: cat === 'eggs' }" @click="cat = 'eggs'">
          彩蛋 {{ data.easter_eggs.found }}/{{ data.easter_eggs.total }}
        </button>
      </div>

      <section v-if="cat === 'eggs' && data.easter_eggs" class="card list ach-list stagger">
        <div v-for="e in data.easter_eggs.eggs" :key="e.key" class="ach" :class="{ done: e.found, secret: !e.found }">
          <div class="medal">
            <Icon :name="e.found ? 'spark' : 'lock'" :size="20" :stroke="2" />
          </div>
          <div class="body">
            <div class="row">
              <b class="nm">{{ e.name }}</b>
              <span v-if="e.found" class="chip small tt">已发现</span>
            </div>
            <div class="desc">{{ e.desc }}</div>
            <div v-if="e.found && e.story" class="flavor">「{{ e.story }}」</div>
          </div>
        </div>
      </section>

      <section v-else class="card list ach-list stagger">
        <div v-for="a in list" :key="a.key" class="ach" :class="{ done: a.achieved, claimed: a.claimed, secret: a.hidden && !a.achieved }">
          <div class="medal">
            <Icon :name="a.hidden && !a.achieved ? 'lock' : 'trophy'" :size="22" :stroke="2" />
          </div>
          <div class="body">
            <div class="row">
              <b class="nm">{{ a.name }}</b>
              <span v-if="a.reward.title" class="chip small tt">称号</span>
            </div>
            <div class="desc">{{ a.desc }}</div>
            <div v-if="a.achieved && a.flavor" class="flavor">「{{ a.flavor }}」</div>
            <div v-if="!a.achieved && !(a.hidden && !a.achieved)" class="prog">
              <div class="bar"><i :style="{ width: (a.progress / a.target) * 100 + '%', background: 'var(--gold)' }" /></div>
              <span class="num">{{ a.progress }}/{{ a.target }}</span>
            </div>
            <div class="rw">
              <span v-if="a.reward.coins" class="rwi"><Icon name="gem" :size="12" :stroke="2.2" />{{ a.reward.coins }}</span>
              <span v-for="(pk, i) in a.reward.packs" :key="i" class="rwi pk"><Icon name="pack" :size="12" :stroke="2.2" />{{ pk }}</span>
              <span v-if="a.reward.title" class="rwi tl">【{{ a.reward.title }}】</span>
            </div>
          </div>
          <div class="act">
            <button v-if="a.achieved && !a.claimed" class="btn small gold" :disabled="busy" @click="claim([a.key])">领取</button>
            <span v-else-if="a.claimed" class="got">已领<br /><small>{{ fmtDay(a.day) }}</small></span>
          </div>
        </div>
      </section>
    </template>
    <div v-else class="empty">加载中…</div>
  </div>
</template>

<style scoped>
.sum {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px;
}

.cup {
  flex: none;
  width: 60px;
  height: 60px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(180deg, #f0c35e, #c0841f);
  color: #fff;
  box-shadow: 0 0 0 5px var(--gold-soft), inset 0 -3px 0 rgba(0, 0, 0, 0.15);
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

.cats {
  display: flex;
  gap: 6px;
  margin: 18px 0 12px;
  overflow-x: auto;
}

.cats button {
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

.cats button.on {
  background: var(--ink);
  border-color: var(--ink);
  color: #fff;
}

.dot {
  position: absolute;
  top: -2px;
  right: -2px;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--red);
}

.ach-list {
  padding: 2px 14px;
}

.ach {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 13px 0;
}

.medal {
  flex: none;
  width: 44px;
  height: 44px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #ece6da;
  color: #b8ad99;
  border: 2px dashed #d6cbb6;
}

.done .medal {
  border: none;
  background: linear-gradient(180deg, #f0c35e, #c0841f);
  color: #fff;
  box-shadow: 0 0 0 3px var(--gold-soft);
}

.secret .medal {
  background: var(--ink);
  color: #8f87a6;
  border: none;
}

.body {
  flex: 1;
  min-width: 0;
}

.nm {
  font-size: 15.5px;
  font-weight: 900;
}

.tt {
  height: 19px;
  background: var(--gold-soft);
  border-color: #ecd49a;
  color: #8a5a0c;
}

.desc {
  font-size: 12.5px;
  color: var(--muted);
}

.flavor {
  margin-top: 3px;
  font-size: 12px;
  font-weight: 700;
  color: var(--ink-2);
}

.prog {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 6px;
}

.prog .bar {
  flex: 1;
  height: 7px;
}

.prog span {
  font-size: 11.5px;
  font-weight: 800;
  color: var(--muted);
}

.rw {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 6px;
}

.rwi {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 1px 7px;
  border-radius: 6px;
  background: var(--paper-2);
  font-size: 11px;
  font-weight: 800;
  color: #8a5a0c;
}

.rwi.pk {
  color: var(--purple);
}

.rwi.tl {
  color: var(--ink-2);
}

.claimed {
  opacity: 0.62;
}

.act {
  flex: none;
  align-self: center;
}

.got {
  display: block;
  font-size: 12px;
  font-weight: 800;
  text-align: center;
  color: var(--muted);
}

.got small {
  font-weight: 600;
  font-size: 10.5px;
}
</style>
