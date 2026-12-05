// Small motion helpers: a spring follower and a pointer-driven 3D tilt.

export const reducedMotion = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

// Springs a set of numbers toward targets on requestAnimationFrame.
// stiffness 170 / damping 20 settles in ~0.5s with a slight, natural overshoot.
export function springs(init, onUpdate, { stiffness = 170, damping = 20 } = {}) {
  const cur = { ...init }
  const target = { ...init }
  const vel = Object.fromEntries(Object.keys(init).map((k) => [k, 0]))
  let raf = 0
  let last = 0

  function step(now) {
    const dt = Math.min(0.032, (now - last) / 1000 || 0.016)
    last = now
    let moving = false
    for (const k in cur) {
      vel[k] += (-stiffness * (cur[k] - target[k]) - damping * vel[k]) * dt
      cur[k] += vel[k] * dt
      if (Math.abs(vel[k]) > 0.02 || Math.abs(cur[k] - target[k]) > 0.02) moving = true
      else {
        cur[k] = target[k]
        vel[k] = 0
      }
    }
    onUpdate(cur)
    raf = moving ? requestAnimationFrame(step) : 0
  }

  return {
    cur,
    set(t) {
      Object.assign(target, t)
      if (!raf) {
        last = performance.now()
        raf = requestAnimationFrame(step)
      }
    },
    jump(t) {
      Object.assign(target, t)
      Object.assign(cur, t)
      for (const k in vel) vel[k] = 0
      onUpdate(cur)
    },
    stop() {
      cancelAnimationFrame(raf)
      raf = 0
    },
  }
}

// Tilts an element toward the pointer and lets it sway gently when left alone.
// Writes transform on the element and --gx/--gy (glare position, %) for shine layers.
export function tilt(getEl, { max = 12, sway = true } = {}) {
  let active = false
  let swayRaf = 0
  const s = springs({ rx: 0, ry: 0 }, ({ rx, ry }) => {
    const el = getEl()
    if (!el) return
    el.style.transform = `rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg)`
    el.style.setProperty('--gx', `${(50 + (ry / max) * 40).toFixed(1)}%`)
    el.style.setProperty('--gy', `${(50 - (rx / max) * 40).toFixed(1)}%`)
  }, { stiffness: 120, damping: 14 })

  function idle(now) {
    if (!active) s.set({ rx: Math.sin(now / 1300) * max * 0.22, ry: Math.cos(now / 1700) * max * 0.35 })
    swayRaf = requestAnimationFrame(idle)
  }

  return {
    point(e) {
      const el = getEl()
      if (!el) return
      const r = el.getBoundingClientRect()
      const x = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width))
      const y = Math.min(1, Math.max(0, (e.clientY - r.top) / r.height))
      active = true
      s.set({ rx: (0.5 - y) * 2 * max, ry: (x - 0.5) * 2 * max })
    },
    release() {
      active = false
      s.set({ rx: 0, ry: 0 })
    },
    reset() {
      active = false
      s.jump({ rx: 0, ry: 0 })
    },
    start() {
      if (sway && !swayRaf && !reducedMotion()) swayRaf = requestAnimationFrame(idle)
    },
    stop() {
      cancelAnimationFrame(swayRaf)
      swayRaf = 0
      s.stop()
    },
  }
}
