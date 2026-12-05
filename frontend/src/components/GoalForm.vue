<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { ATTRS, DIFFS, KINDS } from '../constants'
import { loadMeta, store, toast } from '../store'
import Icon from './Icon.vue'

const props = defineProps({
  goal: { type: Object, default: null }, // null = create
})
const emit = defineEmits(['saved'])

const editing = computed(() => !!props.goal)
const busy = ref(false)
const confirmDelete = ref(false)
const form = reactive({
  name: props.goal?.name || '',
  kind: props.goal?.kind || 'daily',
  difficulty: props.goal?.difficulty || 2,
  attribute: props.goal?.attribute || 'INT',
  weekly_target: props.goal?.weekly_target || 3,
  due_day: props.goal?.due_day || '',
  description: props.goal?.description || '',
})
const EXP = { 1: 10, 2: 20, 3: 40 }
const COINS = { 1: 5, 2: 10, 3: 20 }

onMounted(() => loadMeta().catch(() => {}))

const templates = computed(() => store.meta?.quest_templates || [])

function applyTemplate(t) {
  form.name = t.name
  form.kind = t.kind
  form.difficulty = t.difficulty
  form.attribute = t.attribute
  if (t.weekly_target) form.weekly_target = t.weekly_target
  form.description = t.description || ''
}

async function save() {
  if (!form.name.trim()) return toast('请输入委托名称', 'error')
  busy.value = true
  try {
    if (editing.value) {
      await api('PATCH', `/api/goals/${props.goal.id}`, {
        name: form.name,
        difficulty: form.difficulty,
        attribute: form.attribute,
        weekly_target: form.kind === 'weekly' ? form.weekly_target : null,
        due_day: form.kind === 'todo' && form.due_day ? form.due_day : null,
        clear_due_day: form.kind === 'todo' && !form.due_day,
        description: form.description,
      })
      toast('已保存')
    } else {
      await api('POST', '/api/goals', {
        name: form.name,
        kind: form.kind,
        difficulty: form.difficulty,
        attribute: form.attribute,
        weekly_target: form.kind === 'weekly' ? form.weekly_target : null,
        due_day: form.kind === 'todo' && form.due_day ? form.due_day : null,
        description: form.description,
      })
      toast('委托已接取')
    }
    emit('saved')
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}

async function act(action) {
  busy.value = true
  try {
    if (action === 'delete') await api('DELETE', `/api/goals/${props.goal.id}`)
    else await api('POST', `/api/goals/${props.goal.id}/${action}`)
    toast({ archive: '已归档', restore: '已恢复', delete: '已删除' }[action])
    emit('saved')
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <form @submit.prevent="save">
    <div v-if="!editing && templates.length" class="field">
      <label>公会委托预设</label>
      <div class="tpls">
        <button v-for="t in templates" :key="t.name" type="button" class="tpl" @click="applyTemplate(t)">
          <span class="tk">{{ KINDS[t.kind].name }}</span>
          <b>{{ t.name }}</b>
        </button>
      </div>
    </div>

    <div class="field">
      <label>委托名称</label>
      <input v-model="form.name" class="input" maxlength="60" placeholder="输入委托内容" />
    </div>

    <div class="field">
      <label>委托类型</label>
      <div v-if="!editing" class="seg">
        <button v-for="(k, key) in KINDS" :key="key" type="button" :class="{ on: form.kind === key }" @click="form.kind = key">
          {{ k.name }}
        </button>
      </div>
      <div v-else class="chip">{{ KINDS[form.kind].full }}</div>
    </div>

    <div v-if="form.kind === 'weekly'" class="field">
      <label>每周达成次数</label>
      <div class="seg">
        <button v-for="n in 7" :key="n" type="button" :class="{ on: form.weekly_target === n }" @click="form.weekly_target = n">
          {{ n }}
        </button>
      </div>
    </div>

    <div v-if="form.kind === 'todo'" class="field">
      <label>期限（选填）</label>
      <input v-model="form.due_day" type="date" class="input" />
    </div>

    <div class="field">
      <label>讨伐星级</label>
      <div class="seg">
        <button v-for="(d, key) in DIFFS" :key="key" type="button" :class="{ on: form.difficulty === Number(key) }" @click="form.difficulty = Number(key)">
          {{ d.name }}<small>{{ EXP[key] }} EXP · {{ COINS[key] }} 柯尔</small>
        </button>
      </div>
    </div>

    <div class="field">
      <label>关联属性</label>
      <div class="attrs">
        <button
          v-for="(a, key) in ATTRS"
          :key="key"
          type="button"
          class="attr"
          :class="{ on: form.attribute === key }"
          :style="{ '--ac': a.color }"
          @click="form.attribute = key"
        >
          <b>{{ key }}</b>
          <span>{{ a.name }}</span>
        </button>
      </div>
    </div>

    <div class="field">
      <label>委托细则（选填）</label>
      <textarea v-model="form.description" class="textarea" maxlength="500" placeholder="执行标准或补充契约" />
    </div>

    <button class="btn block" type="submit" :disabled="busy">{{ editing ? '保存变更' : '接取委托' }}</button>

    <div v-if="editing" class="danger-zone">
      <button v-if="!goal.archived" type="button" class="btn small ghost" :disabled="busy" @click="act('archive')">
        <Icon name="archive" :size="16" />归档
      </button>
      <button v-else type="button" class="btn small ghost" :disabled="busy" @click="act('restore')">
        <Icon name="restore" :size="16" />恢复
      </button>
      <button v-if="!confirmDelete" type="button" class="btn small danger" :disabled="busy" @click="confirmDelete = true">
        <Icon name="trash" :size="16" />删除
      </button>
      <button v-else type="button" class="btn small danger" :disabled="busy" @click="act('delete')">确认永久删除</button>
    </div>
  </form>
</template>

<style scoped>
.tpls {
  display: flex;
  gap: 7px;
  overflow-x: auto;
  padding-bottom: 4px;
}

.tpl {
  flex: none;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 32px;
  padding: 0 11px;
  border-radius: 999px;
  border: 1.5px solid var(--line);
  background: #fff;
  color: var(--ink);
  font-size: 12.5px;
  white-space: nowrap;
}

.tpl:active {
  transform: scale(0.96);
}

.tk {
  font-size: 10.5px;
  font-weight: 900;
  color: var(--gold);
}

.attrs {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 6px;
}

.attr {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 8px 0;
  border-radius: 12px;
  border: 1.5px solid var(--line);
  background: #fff;
  color: var(--muted);
  font-size: 12px;
  font-weight: 700;
  transition: all 0.15s;
}

.attr b {
  font-size: 13px;
  font-weight: 900;
  letter-spacing: 0.05em;
}

.attr.on {
  border-color: var(--ac);
  background: var(--ac);
  color: #fff;
}

.danger-zone {
  display: flex;
  gap: 8px;
  margin-top: 18px;
}

.danger-zone .btn {
  flex: 1;
}
</style>
