// Sound effects + haptics. Everything is synthesized with Web Audio at play time,
// so there are no audio files to download. Settings live in localStorage.
import { reactive, watch } from 'vue'

const KEY = 'lq_fx'
const saved = (() => {
  try {
    return JSON.parse(localStorage.getItem(KEY)) || {}
  } catch {
    return {}
  }
})()

export const fx = reactive({
  sound: saved.sound ?? true,
  volume: saved.volume ?? 0.7,
  haptics: saved.haptics ?? true,
})

let ctx = null
let master = null
let wet = null
let noiseBuf = null

watch(fx, () => {
  try {
    localStorage.setItem(KEY, JSON.stringify(fx))
  } catch {
    /* private mode */
  }
  if (master) master.gain.setTargetAtTime(fx.volume, ctx.currentTime, 0.03)
})

// ---------- engine ----------

function makeNoise(c) {
  const buf = c.createBuffer(1, c.sampleRate, c.sampleRate)
  const d = buf.getChannelData(0)
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1
  return buf
}

function makeImpulse(c, seconds, decay) {
  const len = Math.floor(c.sampleRate * seconds)
  const buf = c.createBuffer(2, len, c.sampleRate)
  for (let ch = 0; ch < 2; ch++) {
    const d = buf.getChannelData(ch)
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len) ** decay
  }
  return buf
}

function setup() {
  const AC = window.AudioContext || window.webkitAudioContext
  if (!AC) return null
  ctx = new AC({ latencyHint: 'interactive' })
  const comp = ctx.createDynamicsCompressor()
  comp.threshold.value = -16
  comp.knee.value = 12
  comp.ratio.value = 4
  comp.attack.value = 0.003
  comp.release.value = 0.2
  master = ctx.createGain()
  master.gain.value = fx.volume
  master.connect(comp)
  comp.connect(ctx.destination)
  const verb = ctx.createConvolver()
  verb.buffer = makeImpulse(ctx, 1.8, 3)
  wet = ctx.createGain()
  wet.gain.value = 0.3
  wet.connect(verb)
  verb.connect(master)
  noiseBuf = makeNoise(ctx)
  return ctx
}

// Returns a running context, or null (sound off, unsupported, or not yet unlocked by a tap).
function audio() {
  if (!fx.sound || fx.volume <= 0) return null
  if (!ctx && !setup()) return null
  if (ctx.state !== 'running') {
    ctx.resume().catch(() => {})
    return null
  }
  return ctx
}

function out(node, w) {
  node.connect(master)
  if (w) {
    const s = ctx.createGain()
    s.gain.value = w
    node.connect(s)
    s.connect(wet)
  }
}

function envelope(g, t, a, d, v) {
  g.gain.setValueAtTime(0.0001, t)
  g.gain.exponentialRampToValueAtTime(v, t + a)
  g.gain.exponentialRampToValueAtTime(0.0001, t + a + d)
}

// One oscillator voice with an attack/decay envelope and an optional pitch glide.
function tone({ f, to, glide, type = 'sine', at = 0, a = 0.004, d = 0.2, v = 0.2, wet: w = 0, lp, detune = 0 }) {
  const t = ctx.currentTime + at
  const o = ctx.createOscillator()
  const g = ctx.createGain()
  o.type = type
  o.detune.value = detune
  o.frequency.setValueAtTime(f, t)
  if (to) o.frequency.exponentialRampToValueAtTime(to, t + (glide ?? a + d))
  envelope(g, t, a, d, v)
  if (lp) {
    const filt = ctx.createBiquadFilter()
    filt.type = 'lowpass'
    filt.frequency.value = lp
    o.connect(filt)
    filt.connect(g)
  } else o.connect(g)
  out(g, w)
  o.start(t)
  o.stop(t + a + d + 0.05)
}

// Filtered noise burst (swishes, rips, thuds).
function noise({ at = 0, a = 0.002, d = 0.1, v = 0.2, type = 'bandpass', f = 2000, to, q = 1, wet: w = 0 }) {
  const t = ctx.currentTime + at
  const src = ctx.createBufferSource()
  src.buffer = noiseBuf
  const filt = ctx.createBiquadFilter()
  filt.type = type
  filt.Q.value = q
  filt.frequency.setValueAtTime(f, t)
  if (to) filt.frequency.exponentialRampToValueAtTime(to, t + a + d)
  const g = ctx.createGain()
  envelope(g, t, a, d, v)
  src.connect(filt)
  filt.connect(g)
  out(g, w)
  src.start(t, Math.random() * 0.5)
  src.stop(t + a + d + 0.05)
}

const hz = (midi) => 440 * 2 ** ((midi - 69) / 12)
const vary = (x, p = 0.03) => x * (1 + (Math.random() * 2 - 1) * p)
const PENTA = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]

function arp(notes, { at = 0, step = 0.07, type = 'triangle', d = 0.32, v = 0.12, w = 0.25 } = {}) {
  notes.forEach((n, i) => tone({ f: hz(n), type, at: at + i * step, d, v, wet: w }))
}

function shimmer(at = 0, n = 8, v = 0.03) {
  for (let i = 0; i < n; i++) {
    tone({ f: hz(96 + PENTA[Math.floor(Math.random() * 8)]), at: at + i * 0.045, a: 0.002, d: 0.2, v, wet: 0.7 })
  }
}

function bell(note, at = 0, v = 0.1) {
  const f = hz(note)
  for (const [m, g] of [[1, 1], [2.76, 0.35], [5.4, 0.16], [8.93, 0.07]]) {
    if (f * m > Math.min(16000, ctx.sampleRate / 2.2)) continue
    tone({ f: f * m, at, a: 0.002, d: 1.3 / m ** 0.35, v: v * g, wet: 0.4 })
  }
}

function boom(at = 0, v = 0.35, from = 110) {
  tone({ f: from, to: 38, glide: 0.5, at, a: 0.004, d: 0.7, v })
  noise({ at, type: 'lowpass', f: 900, to: 120, d: 0.3, v: v * 0.5 })
}

// ---------- the sounds ----------

const SOUNDS = {
  tap() {
    tone({ f: vary(1700, 0.05), to: 1000, a: 0.001, d: 0.035, v: 0.05 })
  },
  // Each check-in today climbs a pentatonic step, so a streak of check-ins plays a little melody.
  check(combo = 0) {
    const f = hz(74 + PENTA[Math.min(combo, PENTA.length - 1)])
    noise({ type: 'highpass', f: 5000, d: 0.02, v: 0.07 })
    tone({ f: f * 1.5, to: f, glide: 0.035, type: 'triangle', a: 0.002, d: 0.34, v: 0.2, wet: 0.15 })
    tone({ f: f * 2, a: 0.002, d: 0.24, v: 0.06, at: 0.012, wet: 0.25 })
    tone({ f: f * 3, at: 0.08, a: 0.002, d: 0.28, v: 0.035, wet: 0.4 })
  },
  undo() {
    tone({ f: hz(79), to: hz(72), glide: 0.14, type: 'triangle', d: 0.2, v: 0.12 })
  },
  coin() {
    tone({ f: hz(83), type: 'triangle', a: 0.001, d: 0.07, v: 0.1 })
    tone({ f: hz(88), type: 'triangle', at: 0.065, a: 0.001, d: 0.32, v: 0.1, wet: 0.25 })
    tone({ f: hz(100), at: 0.065, a: 0.001, d: 0.2, v: 0.025, wet: 0.3 })
  },
  heal() {
    arp([72, 76, 79], { step: 0.055, type: 'sine', d: 0.5, v: 0.08, w: 0.4 })
  },
  hit(crit = false) {
    tone({ f: 170, to: 48, glide: 0.16, a: 0.002, d: 0.22, v: 0.3 })
    noise({ type: 'lowpass', f: 2200, to: 300, d: 0.13, v: 0.22 })
    if (crit) {
      tone({ f: 1250, type: 'square', lp: 3000, d: 0.3, v: 0.05, wet: 0.35 })
      noise({ type: 'highpass', f: 6000, d: 0.1, v: 0.12 })
    }
  },
  levelup() {
    arp([72, 76, 79, 84], { step: 0.075, d: 0.35, v: 0.14 })
    for (const n of [84, 88, 91]) tone({ f: hz(n), at: 0.32, a: 0.01, d: 1.1, v: 0.05, wet: 0.45 })
    shimmer(0.32)
  },
  fullclear() {
    arp([67, 72, 76, 79, 84], { step: 0.07, d: 0.3, v: 0.13 })
    for (const n of [72, 76, 79, 84]) tone({ f: hz(n), at: 0.38, a: 0.02, d: 1.2, v: 0.045, wet: 0.45 })
    shimmer(0.38, 10)
  },
  skill() {
    noise({ type: 'bandpass', f: 500, to: 6000, q: 1.5, a: 0.08, d: 0.12, v: 0.1 })
    bell(88, 0.12, 0.09)
    shimmer(0.18, 6)
  },
  bell() {
    bell(84)
    bell(91, 0.14, 0.07)
  },
  rewards() {
    arp([76, 79, 84], { step: 0.06, type: 'sine', d: 0.4, v: 0.09, w: 0.35 })
    bell(91, 0.2, 0.06)
  },
  bossAppear() {
    tone({ f: hz(31), type: 'sawtooth', lp: 380, a: 0.35, d: 1.9, v: 0.2 })
    tone({ f: hz(32), type: 'sawtooth', lp: 380, a: 0.35, d: 1.9, v: 0.12 })
    boom(0, 0.4, 95)
    boom(0.5, 0.3, 85)
  },
  victory() {
    arp([67, 72, 76], { step: 0.06, d: 0.18, v: 0.12 })
    for (const n of [72, 76, 79, 84]) tone({ f: hz(n), type: 'triangle', at: 0.2, a: 0.01, d: 1.4, v: 0.07, wet: 0.35 })
    boom(0.2, 0.3)
    shimmer(0.25, 14)
  },
  sheetOpen() {
    noise({ type: 'bandpass', f: 500, to: 1600, q: 0.8, a: 0.04, d: 0.13, v: 0.04 })
  },
  sheetClose() {
    noise({ type: 'bandpass', f: 1500, to: 450, q: 0.8, a: 0.02, d: 0.12, v: 0.035 })
  },
  error() {
    tone({ f: hz(57), type: 'square', lp: 1100, d: 0.09, v: 0.07 })
    tone({ f: hz(53), type: 'square', lp: 1100, at: 0.1, d: 0.16, v: 0.07 })
  },
  equip() {
    noise({ type: 'highpass', f: 3500, d: 0.035, v: 0.08 })
    tone({ f: vary(1900), type: 'triangle', d: 0.06, v: 0.08 })
    tone({ f: vary(2650), at: 0.01, d: 0.45, v: 0.035, wet: 0.4 })
  },
  salvage() {
    noise({ type: 'lowpass', f: 1500, to: 400, d: 0.16, v: 0.18 })
    noise({ type: 'bandpass', f: 3000, at: 0.05, d: 0.06, v: 0.06 })
    SOUNDS.coin.call(null)
  },
  buy() {
    SOUNDS.coin()
    bell(91, 0.12, 0.06)
  },
  // ----- pack opening -----
  grab() {
    noise({ type: 'highpass', f: 2500, d: 0.06, v: 0.045 })
  },
  tear(progress = 0, speed = 0.5) {
    noise({
      type: 'bandpass',
      f: 900 + progress * 2600 + Math.random() * 700,
      q: 1.3,
      a: 0.001,
      d: 0.018 + Math.random() * 0.03,
      v: Math.min(0.24, 0.07 + speed * 0.2),
    })
  },
  burst() {
    noise({ type: 'bandpass', f: 350, to: 5200, q: 0.7, a: 0.2, d: 0.28, v: 0.15, wet: 0.25 })
    boom(0.33, 0.33)
  },
  deal() {
    noise({ type: 'bandpass', f: 3200, to: 1400, q: 1, a: 0.004, d: 0.09, v: 0.06 })
  },
  flip() {
    noise({ type: 'bandpass', f: 1600, to: 4400, q: 1.2, a: 0.01, d: 0.08, v: 0.08 })
  },
  // Build-up before a rare card turns over.
  charge(seconds = 0.7) {
    noise({ type: 'bandpass', f: 300, to: 6500, q: 2.2, a: seconds, d: 0.08, v: 0.11, wet: 0.3 })
    tone({ f: hz(48), to: hz(72), glide: seconds, type: 'sawtooth', lp: 900, a: seconds * 0.9, d: 0.15, v: 0.06 })
  },
  reveal(rarity = 'N') {
    if (rarity === 'N') {
      tone({ f: hz(79), type: 'triangle', d: 0.14, v: 0.09 })
    } else if (rarity === 'R') {
      tone({ f: hz(84), type: 'triangle', d: 0.45, v: 0.13, wet: 0.3 })
      tone({ f: hz(91), at: 0.05, d: 0.45, v: 0.05, wet: 0.45 })
    } else if (rarity === 'SR') {
      arp([79, 86, 91], { step: 0.06, d: 0.45, v: 0.12 })
      bell(96, 0.16, 0.05)
    } else if (rarity === 'SSR') {
      boom(0, 0.36, 90)
      arp([72, 76, 79, 84, 88], { step: 0.055, d: 0.4, v: 0.12 })
      for (const n of [76, 79, 84]) tone({ f: hz(n), type: 'triangle', at: 0.28, a: 0.02, d: 1.5, v: 0.05, wet: 0.45 })
      shimmer(0.2, 14)
    } else {
      boom(0, 0.42, 80)
      noise({ type: 'highpass', f: 3000, d: 1.3, v: 0.1, wet: 0.5 })
      for (const [n, dt] of [[60, -8], [67, 8], [72, -6], [76, 6], [83, 0], [86, 0]]) {
        tone({ f: hz(n), type: 'sawtooth', lp: 2600, detune: dt, at: 0.02, a: 0.03, d: 2, v: 0.035, wet: 0.4 })
      }
      bell(96, 0.1, 0.08)
      bell(103, 0.3, 0.06)
      shimmer(0.1, 22, 0.035)
    }
  },
  summary() {
    arp([72, 79, 84], { step: 0.08, type: 'sine', d: 0.6, v: 0.08, w: 0.4 })
  },
  // Rapid 16-hit Starburst Stream crystalline sword-slash barrage!
  starburst() {
    const notes = [64, 67, 71, 74, 76, 79, 83, 86, 88, 91, 95, 98]
    notes.forEach((n, i) => {
      tone({ f: hz(n), type: 'sawtooth', lp: 3600, at: i * 0.042, a: 0.004, d: 0.14, v: 0.06, wet: 0.35 })
    })
    bell(96, 0.54, 0.12)
    bell(103, 0.62, 0.1)
    shimmer(0.5, 16, 0.03)
  },
  easterEgg() {
    arp([76, 83, 88, 95], { step: 0.06, type: 'triangle', d: 0.42, v: 0.09, w: 0.45 })
  },
  grandVictory() {
    arp([60, 64, 67, 72, 76, 79, 84], { step: 0.085, type: 'triangle', d: 1.1, v: 0.09, w: 0.55 })
    bell(96, 0.55, 0.12)
    shimmer(0.3, 24, 0.035)
  },
}

const HAPTICS = {
  check: 18,
  undo: 10,
  hit: (crit) => (crit ? [20, 30, 45] : 12),
  starburst: [18, 25, 18, 25, 18, 25, 65],
  easterEgg: [15, 30, 25],
  grandVictory: [50, 40, 50, 40, 140],
  levelup: [20, 40, 20, 40, 50],
  fullclear: [20, 40, 20, 40, 50],
  bossAppear: [70, 50, 130],
  victory: [40, 40, 90],
  error: [30, 40, 30],
  equip: 10,
  salvage: 15,
  buy: 15,
  grab: 6,
  burst: [12, 30, 30],
  flip: 8,
  charge: (s) => [10, 70, 10, 60, 10, 50, 10, 40].slice(0, Math.max(2, Math.round((s || 0.7) * 8))),
  reveal: (r) => ({ N: 0, R: 12, SR: [15, 30, 25], SSR: [40, 40, 90], UR: [50, 40, 50, 40, 160] })[r],
}

export function buzz(pattern) {
  if (!fx.haptics || !pattern || !navigator.vibrate) return
  try {
    navigator.vibrate(pattern)
  } catch {
    /* ignore */
  }
}

const lastAt = {}

// sfx.check(3), sfx.reveal('SSR') … Each call also fires its haptic pattern.
export const sfx = Object.fromEntries(
  Object.entries(SOUNDS).map(([name, play]) => [
    name,
    (...args) => {
      const h = HAPTICS[name]
      buzz(typeof h === 'function' ? h(...args) : h)
      const now = performance.now()
      if (name !== 'tear' && now - (lastAt[name] || 0) < 40) return // de-dupe bursts
      lastAt[name] = now
      if (!audio()) return
      try {
        play(...args)
      } catch {
        /* never let a sound break the UI */
      }
    },
  ]),
)

// Browsers only allow audio after a user gesture: unlock on the first touch, and
// let iOS treat it as "ambient" audio (respects the silent switch, mixes with music).
export function initSfx() {
  try {
    if (navigator.audioSession) navigator.audioSession.type = 'ambient'
  } catch {
    /* ignore */
  }
  const unlock = () => {
    if (fx.sound && (!ctx || ctx.state !== 'running')) audio()
  }
  for (const ev of ['pointerdown', 'touchend', 'keydown']) window.addEventListener(ev, unlock, { capture: true, passive: true })
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && ctx?.state === 'running') ctx.suspend().catch(() => {})
  })
  // A soft tick on every button/link press, except where a component plays its own sound.
  document.addEventListener(
    'pointerdown',
    (e) => {
      const el = e.target.closest?.('button, a, [role="button"]')
      if (!el || el.disabled || el.closest('[data-nosfx]')) return
      sfx.tap()
    },
    { passive: true },
  )
}
