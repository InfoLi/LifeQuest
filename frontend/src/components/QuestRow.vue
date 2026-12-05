<script setup>
import { computed, ref, watch } from 'vue'
import { ATTRS, DIFFS, fmtDay } from '../constants'
import { store } from '../store'
import Icon from './Icon.vue'

const props = defineProps({
  goal: { type: Object, required: true },
  busy: { type: Boolean, default: false },
  showCheck: { type: Boolean, default: true },
})
const emit = defineEmits(['check', 'open'])

const attr = computed(() => ATTRS[props.goal.attribute] || ATTRS.INT)
const done = computed(() => (props.goal.kind === 'todo' ? props.goal.done : props.goal.done_today))
// Show the stamp the moment it's tapped (busy = request in flight); it reverts if the request fails.
const stamped = computed(() => done.value || props.busy)
const just = ref(false)
let justTimer = null
watch(stamped, (on, was) => {
  if (!on || was) return
  just.value = true
  clearTimeout(justTimer)
  justTimer = setTimeout(() => (just.value = false), 800)
})
const weeklyMet = computed(() => props.goal.kind === 'weekly' && props.goal.week_count >= props.goal.weekly_target)
const overdue = computed(
  () => props.goal.kind === 'todo' && props.goal.due_day && !props.goal.done && props.goal.due_day < (store.state?.today || ''),
)
</script>

<template>
  <div class="quest" :class="{ done: stamped }" @click="emit('open')">
    <span class="attr-tag" :style="{ background: attr.color }">{{ goal.attribute }}</span>
    <div class="main">
      <div class="name">
        <span>{{ goal.name }}</span>
        <span v-if="goal.kind === 'avoid'" class="chip small">戒律</span>
        <span v-if="goal.kind === 'todo'" class="chip small">支线</span>
      </div>
      <div class="sub num">
        <template v-if="goal.kind === 'weekly'">
          <span :class="{ met: weeklyMet }">本周 {{ goal.week_count }}/{{ goal.weekly_target }}</span>
          <span class="sep">·</span>
        </template>
        <template v-if="goal.kind === 'todo'">
          <span :class="{ overdue }">{{ goal.due_day ? '期限 ' + fmtDay(goal.due_day) : '支线委托' }}</span>
        </template>
        <template v-else-if="goal.kind === 'weekly'">
          <span>{{ goal.rank }} {{ goal.proficiency }}</span>
        </template>
        <template v-else>
          <span>{{ goal.rank }} · 熟练度 {{ goal.proficiency }}</span>
        </template>
        <span class="sep">·</span>
        <span class="stars">{{ DIFFS[goal.difficulty].stars }}</span>
      </div>
    </div>
    <button
      v-if="showCheck"
      class="check"
      :class="{ on: stamped, just }"
      :disabled="busy"
      :aria-label="done ? '已达成' : '达成委托'"
      data-nosfx
      @click.stop="emit('check')"
    >
      <Icon name="check" :size="22" :stroke="3" />
      <template v-if="just">
        <i v-for="n in 8" :key="n" class="spark" :style="{ '--a': n * 45 + 'deg' }" />
      </template>
    </button>
  </div>
</template>

<style scoped>
.quest {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 13px 2px;
  cursor: pointer;
}

.main {
  flex: 1;
  min-width: 0;
}

.name {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 16.5px;
  font-weight: 900;
}

.name span:first-child {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sub {
  margin-top: 1px;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--muted);
}

.sep {
  margin: 0 5px;
  color: var(--dim);
}

.stars {
  color: var(--gold);
  letter-spacing: -1px;
}

.met {
  color: var(--green);
  font-weight: 800;
}

.overdue {
  color: var(--red);
  font-weight: 800;
}

.check {
  position: relative;
  flex: none;
  width: 46px;
  height: 46px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  border: 2.5px solid #ddd3c1;
  background: #fff;
  color: transparent;
  transition:
    transform 0.45s var(--spring),
    background-color 0.2s,
    border-color 0.2s,
    color 0.2s;
}

.check:active {
  transform: scale(0.84);
  transition-duration: 0.08s;
}

.check:disabled {
  cursor: default;
}

.check.on {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--gold-2);
}

.check.just {
  animation: stamp 0.5s cubic-bezier(0.2, 1.6, 0.4, 1);
}

.check.just :deep(.icon) {
  stroke-dasharray: 30;
  animation: draw 0.35s 0.05s var(--ease-out) backwards;
}

.check.just::after {
  content: "";
  position: absolute;
  inset: -3px;
  border-radius: 50%;
  border: 2.5px solid var(--gold-2);
  animation: ring 0.6s var(--ease-out) forwards;
  pointer-events: none;
}

.spark {
  position: absolute;
  left: 50%;
  top: 50%;
  width: 5px;
  height: 5px;
  margin: -2.5px;
  border-radius: 50%;
  background: var(--gold-2);
  pointer-events: none;
  animation: spark 0.55s var(--ease-out) forwards;
}

.spark:nth-child(even) {
  background: var(--gold);
  width: 4px;
  height: 4px;
}

@keyframes stamp {
  from {
    transform: scale(0.6);
  }
}

@keyframes draw {
  from {
    stroke-dashoffset: 30;
  }
}

@keyframes ring {
  from {
    opacity: 1;
    transform: scale(0.85);
  }
  to {
    opacity: 0;
    transform: scale(1.75);
  }
}

@keyframes spark {
  from {
    opacity: 1;
    transform: rotate(var(--a)) translateX(14px) scale(1);
  }
  to {
    opacity: 0;
    transform: rotate(var(--a)) translateX(38px) scale(0.3);
  }
}

.name span:first-child {
  transition: color 0.3s;
}

.done .name {
  color: #a9a1b5;
}
</style>
