<script setup>
import { computed, ref, watch } from 'vue'
import { api } from '../api'
import { ATTRS, DIFFS, KINDS } from '../constants'
import { checkIn, loadState, store, toast, undoCheckIn } from '../store'
import Icon from './Icon.vue'
import Sheet from './Sheet.vue'

const props = defineProps({ goalId: { type: Number, default: null } })
const emit = defineEmits(['close'])

const busy = ref(false)
const note = ref('')
const goal = computed(() => (props.goalId ? store.state?.goals.find((g) => g.id === props.goalId) : null))
const done = computed(() => goal.value && (goal.value.kind === 'todo' ? goal.value.done : goal.value.done_today))
const coins = { 1: 5, 2: 10, 3: 20 }

watch(
  () => props.goalId,
  () => {
    note.value = goal.value?.note_today || ''
  },
)

async function run(fn, msg) {
  busy.value = true
  try {
    await fn()
    if (msg) toast(msg)
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}

const complete = () =>
  run(async () => {
    await checkIn(goal.value, note.value)
    emit('close')
  })
const saveNote = () =>
  run(async () => {
    await api('PATCH', `/api/goals/${goal.value.id}/checkin`, { note: note.value })
    await loadState()
  }, '纪要已保存')
const undo = () =>
  run(async () => {
    await undoCheckIn(goal.value)
    emit('close')
  }, '已撤回记录')
</script>

<template>
  <Sheet :open="!!goal" :title="goal?.name || ''" @close="emit('close')">
    <template v-if="goal">
      <div class="chips">
        <span class="attr-tag" :style="{ background: ATTRS[goal.attribute].color }">{{ ATTRS[goal.attribute].name }}</span>
        <span class="chip">{{ KINDS[goal.kind].full }}</span>
        <span class="chip">{{ DIFFS[goal.difficulty].name }} · {{ goal.exp }} EXP · {{ coins[goal.difficulty] }} 柯尔</span>
        <span v-if="goal.kind === 'weekly'" class="chip">本周 {{ goal.week_count }}/{{ goal.weekly_target }}</span>
      </div>
      <p v-if="goal.description" class="desc">{{ goal.description }}</p>
      <div v-if="goal.kind !== 'todo'" class="prof card">
        <div class="row">
          <b>剑技修习 · {{ goal.rank }}</b>
          <span class="spacer" />
          <span class="num muted">{{ goal.proficiency }}{{ goal.next_tier_at ? ' / ' + goal.next_tier_at : '（极意）' }}</span>
        </div>
        <div class="bar"><i :style="{ width: (goal.proficiency / (goal.next_tier_at || 1000)) * 100 + '%', background: 'var(--purple)' }" /></div>
      </div>
      <div class="field" style="margin-top: 16px">
        <label>行动纪要</label>
        <textarea v-model="note" class="textarea" maxlength="500" placeholder="记录本次行动详情（选填）" />
      </div>
      <div v-if="done" class="row">
        <button class="btn ghost" style="flex: 1" :disabled="busy" @click="saveNote">保存纪要</button>
        <button class="btn danger" style="flex: 1" :disabled="busy" @click="undo"><Icon name="undo" :size="16" />撤回记录</button>
      </div>
      <button v-else class="btn gold block" :disabled="busy" @click="complete"><Icon name="check" :size="18" :stroke="2.6" />达成委托</button>
    </template>
  </Sheet>
</template>

<style scoped>
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}

.chips .attr-tag {
  height: 30px;
  padding: 0 12px;
  border-radius: 999px;
}

.desc {
  margin: 12px 0 0;
  padding: 10px 12px;
  border-radius: 12px;
  background: #fff;
  border: 1.5px dashed var(--line-strong);
  font-size: 14px;
  white-space: pre-wrap;
}

.prof {
  margin-top: 12px;
  padding: 12px 14px;
}

.prof .row {
  margin-bottom: 8px;
  font-size: 13px;
}
</style>
