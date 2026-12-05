export const ATTRS = {
  STR: { name: '力量', color: '#e5484d', hint: '体魄锤炼 · 运动' },
  AGI: { name: '敏捷', color: '#2fa36b', hint: '作息执行 · 早起' },
  INT: { name: '智力', color: '#3f74d6', hint: '阅读研习 · 技艺' },
  VIT: { name: '体质', color: '#e08a2a', hint: '饮食节律 · 睡眠' },
  SPR: { name: '精神', color: '#8257e5', hint: '专注定力 · 心魔克制' },
}

export const RARITY = {
  N: { name: '普通', color: '#8d93a0', bg: 'linear-gradient(180deg,#a7adb8,#7d8390)', glow: 'rgba(141,147,160,.0)' },
  R: { name: '稀有', color: '#3f7fe0', bg: 'linear-gradient(180deg,#5c95ea,#3a62c0)', glow: 'rgba(63,127,224,.45)' },
  SR: { name: '史诗', color: '#7b5ce6', bg: 'linear-gradient(180deg,#9a80ff,#6244d4)', glow: 'rgba(123,92,230,.55)' },
  SSR: { name: '传说', color: '#d39a2c', bg: 'linear-gradient(180deg,#f0c35e,#c0841f)', glow: 'rgba(240,190,80,.7)' },
  UR: { name: '神话', color: '#e0458f', bg: 'linear-gradient(110deg,#ff5fa2,#8a5cff 50%,#3fb8ff)', glow: 'rgba(255,120,200,.7)' },
}
export const RARITY_ORDER = ['N', 'R', 'SR', 'SSR', 'UR']

// Background behind a sprite, per rarity (the night-sky "showcase" on item cards).
export const SHOWCASE = {
  N: 'linear-gradient(180deg,#5d6475 0%,#8a91a3 100%)',
  R: 'linear-gradient(180deg,#1f3d77 0%,#3f6fc4 100%)',
  SR: 'linear-gradient(180deg,#2b2457 0%,#4b3c95 60%,#6a55c2 100%)',
  SSR: 'linear-gradient(180deg,#2a1d3d 0%,#5b3a22 62%,#8f6326 100%)',
  UR: 'linear-gradient(160deg,#3a1f63 0%,#7a2f8f 45%,#2f6fb5 100%)',
}

export const SLOTS = {
  weapon: { name: '武器', icon: 'sword' },
  armor: { name: '防具', icon: 'shirt' },
  acc1: { name: '饰品 Ⅰ', icon: 'ring' },
  acc2: { name: '饰品 Ⅱ', icon: 'ring' },
}

export const KINDS = {
  daily: { name: '日常', full: '日常委托' },
  weekly: { name: '周常', full: '周常委托' },
  todo: { name: '支线', full: '支线委托' },
  avoid: { name: '戒律', full: '戒律委托' },
}

export const DIFFS = {
  1: { name: '简单', stars: '★' },
  2: { name: '普通', stars: '★★' },
  3: { name: '困难', stars: '★★★' },
}

export const WEAPON_ICONS = {
  one_handed: 'sword',
  rapier: 'rapier',
  two_handed: 'greatsword',
  katana: 'katana',
  spear: 'spear',
  sword_shield: 'shield',
}

export const EVENT_STYLE = {
  attack: { color: 'var(--orange)', icon: 'swords' },
  checkin: { color: 'var(--blue)', icon: 'check' },
  boss: { color: 'var(--red)', icon: 'skull' },
  levelup: { color: 'var(--gold)', icon: 'up' },
  skill: { color: 'var(--purple)', icon: 'spark' },
  fullclear: { color: 'var(--gold)', icon: 'star' },
  title: { color: 'var(--gold)', icon: 'medal' },
  achievement: { color: 'var(--gold)', icon: 'trophy' },
  story: { color: 'var(--purple)', icon: 'book' },
  festival: { color: 'var(--gold)', icon: 'star' },
  easter_egg: { color: 'var(--purple)', icon: 'spark' },
  pack: { color: 'var(--purple)', icon: 'pack' },
  loot: { color: 'var(--r-SSR)', icon: 'spark' },
  salvage: { color: 'var(--muted)', icon: 'hammer' },
  redeem: { color: 'var(--green)', icon: 'gift' },
  settle: { color: 'var(--muted)', icon: 'clock' },
  death: { color: 'var(--red)', icon: 'heart' },
  revive: { color: 'var(--green)', icon: 'heart' },
  decay: { color: 'var(--dim)', icon: 'down' },
  system: { color: 'var(--muted)', icon: 'info' },
}

export function fmtDay(iso) {
  const [, m, d] = iso.split('-').map(Number)
  return `${m}月${d}日`
}

export function fmtTime(iso) {
  const t = new Date(iso)
  return `${String(t.getHours()).padStart(2, '0')}:${String(t.getMinutes()).padStart(2, '0')}`
}

export function fmtDate(iso) {
  const [y, m, d] = iso.split('-').map(Number)
  return `${y}.${String(m).padStart(2, '0')}.${String(d).padStart(2, '0')}`
}

export function fmtNum(n) {
  return Number(n || 0).toLocaleString('en-US')
}
