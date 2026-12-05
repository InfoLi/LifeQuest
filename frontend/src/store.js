import { reactive } from 'vue'
import { api } from './api'
import { sfx } from './sfx'

export const store = reactive({
  session: null, // { logged_in, has_player }
  meta: null,
  state: null, // GET /api/state
  effects: [],
  toasts: [],
  opening: null, // pack being opened: { pack, items }
})

let uid = 0

export function toast(text, type = 'info') {
  const id = ++uid
  store.toasts.push({ id, text, type })
  if (type === 'error') sfx.error()
  setTimeout(() => {
    const i = store.toasts.findIndex((t) => t.id === id)
    if (i >= 0) store.toasts.splice(i, 1)
  }, 2600)
}

export function pushEffects(effects) {
  for (const e of effects || []) store.effects.push({ ...e, _id: ++uid })
}

// Keep the home state's player in sync after actions on other pages.
export function setPlayer(player) {
  if (store.state && player) store.state.player = player
}

export async function loadSession() {
  store.session = await api('GET', '/api/session')
  return store.session
}

export async function loadMeta() {
  if (!store.meta) store.meta = await api('GET', '/api/meta')
  return store.meta
}

export async function loadState() {
  store.state = await api('GET', '/api/state')
  return store.state
}

export async function checkIn(goal, note = '') {
  // Play the stamp right away (optimistic); each check-in today climbs one note higher.
  sfx.check((store.state?.goals || []).filter((g) => g.kind !== 'todo' && g.done_today).length)
  const { effects, ...state } = await api('POST', `/api/goals/${goal.id}/checkin`, { note })
  store.state = state
  pushEffects(effects)
}

// 补签: tick a quest for yesterday. The server settles yesterday again (HP refund, full clear, streak).
export async function backfillCheckIn(goal, note = '') {
  sfx.check(0)
  const { effects, ...state } = await api('POST', `/api/goals/${goal.id}/backfill`, { note })
  store.state = state
  pushEffects(effects)
}

export async function undoCheckIn(goal) {
  sfx.undo()
  store.state = await api('DELETE', `/api/goals/${goal.id}/checkin`)
}

export async function ackNotices(ids) {
  await api('POST', '/api/notices/ack', { ids })
  if (store.state) store.state.notices = store.state.notices.filter((n) => !ids.includes(n.id))
}

export async function openPack(pack) {
  const res = await api('POST', `/api/packs/${pack.id}/open`)
  setPlayer(res.player)
  store.opening = { pack: res.pack, items: res.items, effects: res.effects }
  return res
}
