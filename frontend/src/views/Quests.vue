<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import { KINDS } from '../constants'
import { loadState, toast } from '../store'
import GoalForm from '../components/GoalForm.vue'
import Icon from '../components/Icon.vue'
import QuestRow from '../components/QuestRow.vue'
import Sheet from '../components/Sheet.vue'

const tab = ref('active')
const goals = ref([])
const loading = ref(true)
const editing = ref(null) // goal object, or 'new'

async function load() {
  loading.value = true
  try {
    goals.value = await api('GET', `/api/goals?archived=${tab.value === 'archived'}`)
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(tab, load)

const groups = computed(() =>
  ['daily', 'avoid', 'weekly', 'todo']
    .map((kind) => ({
      kind,
      title: KINDS[kind].full,
      items: goals.value.filter((g) => g.kind === kind && (kind !== 'todo' || tab.value === 'archived' || !g.done)),
    }))
    .filter((g) => g.items.length),
)
const doneTodos = computed(() => (tab.value === 'active' ? goals.value.filter((g) => g.kind === 'todo' && g.done) : []))

async function saved() {
  editing.value = null
  await Promise.all([load(), loadState()])
}
</script>

<template>
  <div class="page">
    <header class="page-head">
      <button class="back" aria-label="返回" @click="$router.push('/')"><Icon name="left" :size="24" :stroke="2.4" /></button>
      <div>
        <div class="sub">QUEST BOARD</div>
        <h1>委托板</h1>
      </div>
    </header>

    <div class="tabs">
      <button :class="{ on: tab === 'active' }" @click="tab = 'active'">执行中</button>
      <button :class="{ on: tab === 'archived' }" @click="tab = 'archived'">已归档</button>
    </div>

    <div v-if="loading" class="empty">加载中…</div>
    <template v-else>
      <div v-if="!groups.length && !doneTodos.length" class="card empty first">
        {{ tab === 'active' ? '尚无执行中的委托' : '暂无归档委托' }}
      </div>
      <template v-for="g in groups" :key="g.kind">
        <div class="section-title"><h2>{{ g.title }}</h2><span class="right">{{ g.items.length }}</span></div>
        <section class="card list rows">
          <QuestRow v-for="goal in g.items" :key="goal.id" :goal="goal" :show-check="false" @open="editing = goal" />
        </section>
      </template>
      <template v-if="doneTodos.length">
        <div class="section-title"><h2>已达成支线</h2><span class="right">{{ doneTodos.length }}</span></div>
        <section class="card list rows">
          <QuestRow v-for="goal in doneTodos" :key="goal.id" :goal="goal" :show-check="false" @open="editing = goal" />
        </section>
      </template>
    </template>

    <button v-if="tab === 'active'" class="fab" aria-label="接取委托" @click="editing = 'new'"><Icon name="plus" :size="28" :stroke="2.6" /></button>

    <Sheet :open="!!editing" :title="editing === 'new' ? '接取新委托' : '编辑委托'" @close="editing = null">
      <GoalForm v-if="editing" :key="editing === 'new' ? 'new' : editing.id" :goal="editing === 'new' ? null : editing" @saved="saved" />
    </Sheet>
  </div>
</template>

<style scoped>
.first {
  margin-top: 16px;
}

.rows {
  padding: 2px 16px;
}

.fab {
  position: fixed;
  right: max(20px, calc(50% - 260px));
  bottom: calc(var(--tabbar-h) + var(--safe-bottom) + 14px);
  z-index: 30;
  width: 60px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 50%;
  background: linear-gradient(180deg, #ecc069, var(--gold));
  color: #fff;
  box-shadow: 0 8px 20px rgba(200, 150, 62, 0.45), inset 0 -3px 0 rgba(0, 0, 0, 0.12);
}

.fab:active {
  transform: scale(0.94);
}
</style>
