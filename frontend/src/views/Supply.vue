<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import { RARITY, fmtDay } from '../constants'
import { openPack, store, toast } from '../store'
import Icon from '../components/Icon.vue'
import PackArt from '../components/PackArt.vue'
import RarityTag from '../components/RarityTag.vue'

const data = ref(null)
const busy = ref(false)

async function load() {
  try {
    data.value = await api('GET', '/api/supply')
  } catch (e) {
    toast(e.message, 'error')
  }
}
onMounted(load)
watch(
  () => store.opening,
  (o) => {
    if (!o) load()
  },
)

const progress = computed(() => data.value?.progress)

async function open(pack) {
  if (busy.value) return
  busy.value = true
  try {
    await openPack(pack)
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="page">
    <header class="page-head">
      <div>
        <div class="sub">LOOT COFFERS</div>
        <h1>战利品秘匣</h1>
      </div>
      <span class="spacer" />
      <span class="chip">已解封 {{ data?.opened ?? 0 }} 匣</span>
    </header>

    <template v-if="data">
      <section v-if="data.packs.length" class="shelf stagger">
        <button v-for="p in data.packs" :key="p.id" class="slot" :disabled="busy" @click="open(p)">
          <PackArt :pack="p" :width="132" />
          <div class="src">{{ p.source }}</div>
          <div class="day">{{ fmtDay(p.day) }} · 第 {{ p.floor }} 层</div>
        </button>
      </section>
      <section v-else class="card empty-shelf">
        <Icon name="pack" :size="34" :stroke="1.4" />
        <b>尚无待解封的秘匣</b>
      </section>

      <div class="section-title"><h2>掉落进度</h2></div>
      <section class="card prog">
        <div class="pr">
          <div class="lab">
            <b>黑铁秘匣</b>
            <span class="num">{{ progress.basic.value }}/{{ progress.basic.every }} 次委托</span>
          </div>
          <div class="bar"><i :style="{ width: (progress.basic.value / progress.basic.every) * 100 + '%', background: 'linear-gradient(90deg,#5c95ea,#86a9dc)' }" /></div>
        </div>
        <div class="attrs">
          <div v-for="a in progress.attr" :key="a.attr" class="pr small">
            <div class="lab">
              <b>{{ a.name }}秘匣</b>
              <span class="num">{{ a.value }}/{{ a.every }}</span>
            </div>
            <div class="bar"><i :style="{ width: (a.value / a.every) * 100 + '%', background: a.colors[1] }" /></div>
          </div>
        </div>
        <div class="pity">
          <Icon name="sparkles" :size="16" />
          <span>星辉保底：<b class="num">{{ progress.pity.every - progress.pity.value }}</b> 匣内必出 SSR 及以上</span>
        </div>
      </section>

      <div class="section-title"><h2>战利品来源</h2></div>
      <section class="card list sources">
        <div v-for="s in data.sources" :key="s.name" class="srow">
          <div class="sn">
            <b>{{ s.name }}</b>
            <span>{{ s.how }}</span>
          </div>
          <span class="chip small">{{ s.size }} 件</span>
          <RarityTag v-if="s.guarantee" :rarity="s.guarantee" size="sm" />
        </div>
      </section>

      <div class="section-title"><h2>品质分布</h2></div>
      <section class="card rates">
        <div v-for="(rate, r) in data.rates" :key="r" class="rate">
          <RarityTag :rarity="r" size="sm" />
          <span class="rn">{{ RARITY[r].name }}</span>
          <div class="bar"><i :style="{ width: Math.max(2, rate * 100 * 1.6) + '%', background: RARITY[r].bg }" /></div>
          <b class="num">{{ (rate * 100).toFixed(1) }}%</b>
        </div>
      </section>
    </template>
    <div v-else class="empty">加载中…</div>
  </div>
</template>

<style scoped>
.shelf {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 18px 12px;
  padding: 18px 8px 10px;
  border-radius: 22px;
  background: linear-gradient(180deg, #e9dfcb, #ded1b8);
  box-shadow: inset 0 2px 6px rgba(80, 60, 30, 0.15);
}

.slot {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  border: none;
  background: none;
  padding: 0;
  transition: transform 0.5s var(--spring);
}

.slot:active {
  transform: scale(0.93) rotate(-1deg);
  transition-duration: 0.1s;
}

.src {
  margin-top: 6px;
  font-size: 12.5px;
  font-weight: 900;
}

.day {
  font-size: 11px;
  font-weight: 600;
  color: var(--muted);
}

.empty-shelf {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 32px 16px;
  color: var(--muted);
  text-align: center;
}

.empty-shelf b {
  color: var(--ink-2);
  font-size: 15px;
}

.prog {
  display: grid;
  gap: 14px;
}

.lab {
  display: flex;
  justify-content: space-between;
  margin-bottom: 5px;
  font-size: 14px;
}

.lab span {
  font-size: 12px;
  font-weight: 700;
  color: var(--muted);
}

.attrs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px 14px;
}

.small .lab {
  font-size: 12.5px;
}

.small .bar {
  height: 7px;
}

.pity {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--gold-soft);
  color: #7a5414;
  font-size: 13px;
  font-weight: 700;
}

.sources {
  padding: 4px 16px;
}

.srow {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 11px 0;
}

.sn {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.sn b {
  font-size: 14.5px;
}

.sn span {
  font-size: 12px;
  color: var(--muted);
}

.rates {
  display: grid;
  gap: 9px;
}

.rate {
  display: grid;
  grid-template-columns: 34px 34px 1fr 50px;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.rn {
  font-weight: 800;
  color: var(--muted);
  font-size: 12px;
}

.rate b {
  text-align: right;
}
</style>
