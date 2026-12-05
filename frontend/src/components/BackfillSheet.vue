<script setup>
import { computed, ref, watch } from 'vue'
import { ATTRS, KINDS, fmtDay } from '../constants'
import { backfillCheckIn, store, toast } from '../store'
import Icon from './Icon.vue'
import Sheet from './Sheet.vue'

// 补签: yesterday's quests that were done but never ticked. One tap arms a row, a second confirms.
const props = defineProps({ open: { type: Boolean, default: false } })
const emit = defineEmits(['close', 'done'])

const info = computed(() => store.state?.backfill || { day: '', missed: 0, goals: [] })
const daily = computed(() => info.value.goals.filter((g) => g.kind !== 'weekly'))
const weekly = computed(() => info.value.goals.filter((g) => g.kind === 'weekly'))
// Weeks run Monday to Sunday: if yesterday was a Sunday, its week is already over.
const weekName = computed(() => (info.value.day && new Date(`${info.value.day}T12:00:00`).getDay() === 0 ? '上周' : '本周'))
const armed = ref(null)
const busy = ref(null)
let disarm = null

watch(
  () => props.open,
  () => (armed.value = null),
)

async function tap(goal) {
  if (busy.value) return
  if (armed.value !== goal.id) {
    armed.value = goal.id
    clearTimeout(disarm)
    disarm = setTimeout(() => (armed.value = null), 3000)
    return
  }
  clearTimeout(disarm)
  armed.value = null
  busy.value = goal.id
  try {
    await backfillCheckIn(goal)
    toast(`已补签【${goal.name}】`)
    emit('done')
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = null
  }
}
</script>

<template>
  <Sheet :open="open" :title="info.day ? `补签 · ${fmtDay(info.day)}（昨天）` : '补签'" @close="emit('close')">
    <p class="intro">
      昨天做了但忘了打卡，可以在这里补上。奖励照常发放，昨天因漏签扣的 HP 会退回，补齐后算作全清、连续天数接上。
      <b>补签后不能撤回。</b>
    </p>

    <div v-if="!info.goals.length" class="card empty">昨天的委托都已经记录了</div>

    <template v-for="group in [{ title: '日常', items: daily }, { title: '周常', items: weekly }]" :key="group.title">
      <template v-if="group.items.length">
        <div class="bt">{{ group.title }} · {{ group.items.length }}</div>
        <div class="card list bl">
          <div v-for="g in group.items" :key="g.id" class="bi">
            <span class="attr-tag" :style="{ background: ATTRS[g.attribute].color }">{{ g.attribute }}</span>
            <div class="spacer">
              <b>{{ g.name }}</b>
              <div class="sub num">
                <span v-if="g.kind === 'avoid'">{{ KINDS.avoid.name }} · </span>
                <span v-if="g.kind === 'weekly'">{{ weekName }} {{ g.week_count }}/{{ g.weekly_target }} · </span>
                <span>+{{ g.exp }} EXP</span>
              </div>
            </div>
            <button
              class="btn small"
              :class="armed === g.id ? 'gold' : 'ghost'"
              :disabled="busy !== null && busy !== g.id"
              @click="tap(g)"
            >
              <Icon v-if="armed !== g.id" name="check" :size="15" :stroke="2.6" />
              {{ busy === g.id ? '补签中…' : armed === g.id ? '确认补签' : '补签' }}
            </button>
          </div>
        </div>
      </template>
    </template>
  </Sheet>
</template>

<style scoped>
.intro {
  margin: 0 0 14px;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.65;
}

.intro b {
  color: var(--ink);
}

.bt {
  margin: 14px 2px 8px;
  font-size: 13px;
  font-weight: 900;
  color: var(--muted);
  letter-spacing: 0.08em;
}

.bl {
  padding: 2px 14px;
}

.bi {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 60px;
  padding: 8px 0;
}

.bi b {
  display: block;
  font-size: 15px;
}

.sub {
  margin-top: 2px;
  color: var(--muted);
  font-size: 12px;
}

.bi .btn {
  flex: none;
  min-width: 92px;
}
</style>
