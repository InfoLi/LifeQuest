<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { fmtDay, fmtNum } from '../constants'
import { sfx } from '../sfx'
import { loadState, pushEffects, setPlayer, store, toast } from '../store'
import Icon from '../components/Icon.vue'
import Sheet from '../components/Sheet.vue'

const data = ref(null)
const busy = ref(false)
const editing = ref(null) // reward being edited, {} for new
const confirming = ref(null)
const form = reactive({ name: '', price: 100, icon: '🎁', description: '' })
const ICONS = ['🎁', '🧋', '🍰', '🍜', '🎮', '🎬', '📚', '🎧', '👟', '✈️', '💆', '🛌', '🍺', '🛍️', '🎨', '🏖️']

async function load() {
  try {
    data.value = await api('GET', '/api/shop')
    if (!store.state) await loadState()
  } catch (e) {
    toast(e.message, 'error')
  }
}
onMounted(load)

const perDay = computed(() => {
  if (!data.value || !store.state) return 0
  const daily = store.state.goals.filter((g) => g.kind === 'daily' || g.kind === 'avoid')
  if (!daily.length) return 0
  return daily.reduce((n, g) => n + data.value.earn.per_checkin[g.difficulty], 0) + data.value.earn.full_clear
})

function edit(r) {
  editing.value = r || {}
  Object.assign(form, r ? { name: r.name, price: r.price, icon: r.icon, description: r.description } : { name: '', price: 100, icon: '🎁', description: '' })
}

async function run(fn) {
  busy.value = true
  try {
    await fn()
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}

const save = () =>
  run(async () => {
    if (!form.name.trim()) throw new Error('请输入犒赏名称')
    const body = { ...form, price: Number(form.price) }
    data.value = editing.value.id ? await api('PATCH', `/api/rewards/${editing.value.id}`, body) : await api('POST', '/api/rewards', body)
    editing.value = null
    toast('已保存')
  })

const remove = () =>
  run(async () => {
    data.value = await api('DELETE', `/api/rewards/${editing.value.id}`)
    editing.value = null
    toast('已移除')
  })

const redeem = () =>
  run(async () => {
    const r = confirming.value
    const { player, effects, ...rest } = await api('POST', `/api/rewards/${r.id}/redeem`)
    data.value = rest
    setPlayer(player)
    confirming.value = null
    sfx.buy()
    toast(`已兑换【${r.name}】`)
    pushEffects(effects)
  })
</script>

<template>
  <div class="page">
    <header class="page-head">
      <button class="back" aria-label="返回" @click="$router.back()"><Icon name="left" :size="24" :stroke="2.4" /></button>
      <div>
        <div class="sub">AGIL'S TRADING POST</div>
        <h1>城镇商会</h1>
      </div>
    </header>

    <template v-if="data">
      <div class="shop-scene">
        <img src="/sprites/aincrad/scenes/agil-shop.webp" alt="艾基尔的杂货店" />
      </div>
      <section class="wallet dark-bar">
        <span class="shopkeeper"><img src="/sprites/aincrad/agil.png" alt="艾基尔" /></span>
        <div class="spacer">
          <small>持有柯尔</small>
          <b class="num">{{ fmtNum(data.coins) }}</b>
        </div>
        <div v-if="perDay" class="rate">
          全清日收益
          <b class="num">+{{ perDay }}</b>
        </div>
      </section>

      <div class="section-title"><h2>商会陈列</h2></div>
      <div class="grid stagger">
        <div v-for="r in data.rewards" :key="r.id" class="reward card" @click="edit(r)">
          <div class="emoji">{{ r.icon }}</div>
          <b class="rn">{{ r.name }}</b>
          <div class="price num"><img src="/sprites/aincrad/items/col.png" alt="柯尔" class="col-ic" />{{ fmtNum(r.price) }}</div>
          <div v-if="r.times" class="times">已兑 {{ r.times }} 次</div>
          <button
            class="btn small block"
            :class="{ gold: data.coins >= r.price }"
            :disabled="data.coins < r.price || busy"
            @click.stop="confirming = r"
          >
            {{ data.coins >= r.price ? '兑 换' : `尚差 ${fmtNum(r.price - data.coins)}` }}
          </button>
        </div>
        <button class="reward add" @click="edit(null)">
          <Icon name="plus" :size="28" :stroke="2" />
          <b>上架犒赏</b>
        </button>
      </div>

      <template v-if="data.history.length">
        <div class="section-title"><h2>商会账簿</h2></div>
        <section class="card list hist">
          <div v-for="h in data.history" :key="h.id" class="hrow">
            <span class="he">{{ h.icon }}</span>
            <b class="spacer">{{ h.name }}</b>
            <span class="num muted">-{{ fmtNum(h.price) }}</span>
            <span class="hd">{{ fmtDay(h.day) }}</span>
          </div>
        </section>
      </template>

      <div class="section-title"><h2>柯尔来源</h2></div>
      <section class="card earn">
        <div><span>达成委托</span><b>简单 {{ data.earn.per_checkin[1] }} · 普通 {{ data.earn.per_checkin[2] }} · 困难 {{ data.earn.per_checkin[3] }}</b></div>
        <div><span>当日全清</span><b>+{{ data.earn.full_clear }}</b></div>
        <div><span>讨伐领主</span><b>{{ data.earn.boss_per_floor }} × 楼层</b></div>
        <div><span>功勋褒奖</span><b>30 – 1000</b></div>
        <div><span>拆解装备</span><b>N {{ data.earn.salvage.N }} · R {{ data.earn.salvage.R }} · SR {{ data.earn.salvage.SR }} · SSR {{ data.earn.salvage.SSR }} · UR {{ data.earn.salvage.UR }}</b></div>
      </section>
    </template>
    <div v-else class="empty">加载中…</div>

    <Sheet :open="!!editing" :title="editing?.id ? '编辑犒赏' : '上架犒赏'" @close="editing = null">
      <form @submit.prevent="save">
        <div class="field">
          <label>纹章图标</label>
          <div class="icons">
            <button v-for="i in ICONS" :key="i" type="button" :class="{ on: form.icon === i }" @click="form.icon = i">{{ i }}</button>
          </div>
        </div>
        <div class="field">
          <label>犒赏名称</label>
          <input v-model="form.name" class="input" maxlength="60" placeholder="输入名称" />
        </div>
        <div class="field">
          <label>标价（柯尔）</label>
          <input v-model.number="form.price" class="input num" type="number" min="1" max="1000000" />
          <div class="seg presets">
            <button v-for="v in [100, 300, 800, 2000, 5000]" :key="v" type="button" :class="{ on: form.price === v }" @click="form.price = v">{{ v }}</button>
          </div>
          <div v-if="perDay" class="hint">约合 {{ Math.max(1, Math.round(form.price / perDay)) }} 个全清日</div>
        </div>
        <div class="field">
          <label>契约备注（选填）</label>
          <textarea v-model="form.description" class="textarea" maxlength="300" placeholder="补充说明" />
        </div>
        <button class="btn block" type="submit" :disabled="busy">保 存</button>
        <button v-if="editing?.id" type="button" class="btn danger block" style="margin-top: 10px" :disabled="busy" @click="remove">
          <Icon name="trash" :size="16" />下架该条目
        </button>
      </form>
    </Sheet>

    <Sheet :open="!!confirming" title="确认兑换" @close="confirming = null">
      <div v-if="confirming" class="confirm">
        <div class="emoji xl">{{ confirming.icon }}</div>
        <b>{{ confirming.name }}</b>
        <p v-if="confirming.description" class="muted">{{ confirming.description }}</p>
        <p>支出 <b class="num">{{ fmtNum(confirming.price) }}</b> 柯尔，结余 <b class="num">{{ fmtNum(data.coins - confirming.price) }}</b></p>
        <button class="btn gold block" :disabled="busy" @click="redeem">确认兑换</button>
      </div>
    </Sheet>
  </div>
</template>

<style scoped>
.shop-scene {
  width: 100%;
  aspect-ratio: 16 / 7;
  margin-bottom: 10px;
  border-radius: 16px;
  border: 2.5px solid var(--ink);
  overflow: hidden;
}

.shop-scene img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  image-rendering: pixelated;
}

.col-ic {
  width: 16px;
  height: 16px;
  object-fit: contain;
  image-rendering: pixelated;
}

.wallet {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 18px;
}

.shopkeeper {
  flex: none;
  width: 54px;
  height: 54px;
  border-radius: 14px;
  border: 2px solid var(--gold-2);
  background: rgba(243, 239, 230, 0.14);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.shopkeeper img {
  width: 50px;
  height: 50px;
  object-fit: contain;
  image-rendering: pixelated;
}

.wallet small {
  display: block;
  font-size: 11px;
  letter-spacing: 0.3em;
  color: #b9b2cc;
}

.wallet .spacer b {
  font-size: 30px;
  font-weight: 900;
  line-height: 1.1;
}

.rate {
  text-align: right;
  font-size: 11.5px;
  color: #b9b2cc;
}

.rate b {
  display: block;
  font-size: 16px;
  color: var(--gold-2);
}

.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.reward {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 16px 12px 12px;
  text-align: center;
  cursor: pointer;
}

.reward.card + .reward.card {
  margin-top: 0;
}

.emoji {
  font-size: 38px;
  line-height: 1.1;
}

.emoji.xl {
  font-size: 64px;
}

.rn {
  font-size: 15px;
  font-weight: 900;
  line-height: 1.3;
}

.price {
  display: flex;
  align-items: center;
  gap: 3px;
  font-weight: 900;
  color: var(--gold);
}

.times {
  font-size: 11px;
  color: var(--muted);
}

.reward .btn {
  margin-top: 6px;
}

.add {
  justify-content: center;
  min-height: 190px;
  border: 2px dashed var(--line-strong);
  border-radius: var(--radius);
  background: rgba(255, 255, 255, 0.4);
  color: var(--muted);
}

.hist {
  padding: 2px 14px;
}

.hrow {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 0;
  font-size: 14px;
}

.he {
  font-size: 20px;
}

.hd {
  width: 56px;
  text-align: right;
  font-size: 12px;
  color: var(--muted);
}

.earn {
  display: grid;
  gap: 8px;
  font-size: 13px;
}

.earn div {
  display: flex;
  justify-content: space-between;
  gap: 10px;
}

.earn span {
  color: var(--muted);
  font-weight: 700;
  white-space: nowrap;
}

.earn b {
  text-align: right;
}

.icons {
  display: grid;
  grid-template-columns: repeat(8, 1fr);
  gap: 6px;
}

.icons button {
  aspect-ratio: 1;
  border-radius: 10px;
  border: 1.5px solid var(--line);
  background: #fff;
  font-size: 20px;
}

.icons button.on {
  border-color: var(--ink);
  box-shadow: 0 0 0 2px var(--ink);
}

.presets {
  margin-top: 8px;
}

.presets button {
  min-width: 0;
  min-height: 34px;
}

.confirm {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  text-align: center;
}

.confirm > b {
  font-size: 20px;
}

.confirm p {
  margin: 4px 0;
}

.confirm .btn {
  margin-top: 10px;
}
</style>
