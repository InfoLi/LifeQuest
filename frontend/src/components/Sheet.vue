<script setup>
import { ref, watch } from 'vue'
import { sfx } from '../sfx'
import Icon from './Icon.vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, default: '' },
  plain: { type: Boolean, default: false }, // no header / padding, for full cards
})
const emit = defineEmits(['close'])

const sheetEl = ref(null)
const backdropEl = ref(null)

watch(
  () => props.open,
  (open) => {
    document.body.style.overflow = open ? 'hidden' : ''
    if (open) sfx.sheetOpen()
    else sfx.sheetClose()
  },
)

// Drag the top of the sheet down to dismiss it (a quick flick also works).
let drag = null

function grab(e) {
  if (e.button > 0 || e.target.closest('button, input, select, textarea, a')) return
  drag = { y: e.clientY, dy: 0, h: sheetEl.value.offsetHeight, hist: [[e.timeStamp, e.clientY]] }
  e.currentTarget.setPointerCapture?.(e.pointerId)
  sheetEl.value.style.transition = 'none'
}

function pull(e) {
  if (!drag) return
  const raw = e.clientY - drag.y
  drag.dy = raw > 0 ? raw : raw / 6 // a little resistance upward
  drag.hist.push([e.timeStamp, e.clientY])
  if (drag.hist.length > 5) drag.hist.shift()
  sheetEl.value.style.transform = `translateY(${drag.dy}px)`
  if (backdropEl.value) backdropEl.value.style.backgroundColor = `rgba(34, 29, 51, ${0.42 * (1 - Math.max(0, drag.dy) / drag.h)})`
}

function letGo(e) {
  if (!drag) return
  const d = drag
  drag = null
  const [t0, y0] = d.hist[0]
  const v = (e.clientY - y0) / Math.max(1, e.timeStamp - t0) // px per ms
  const el = sheetEl.value
  if (d.dy > Math.min(140, d.h * 0.3) || (v > 0.6 && d.dy > 10)) {
    el.style.transition = 'transform 0.28s cubic-bezier(0.32, 0.72, 0, 1)'
    el.style.transform = 'translateY(105%)'
    emit('close')
  } else {
    el.style.transition = 'transform 0.5s cubic-bezier(0.34, 1.3, 0.5, 1)'
    el.style.transform = ''
    if (backdropEl.value) backdropEl.value.style.backgroundColor = ''
  }
}

function clean() {
  if (sheetEl.value) {
    sheetEl.value.style.transition = ''
    sheetEl.value.style.transform = ''
  }
  if (backdropEl.value) backdropEl.value.style.backgroundColor = ''
}
</script>

<template>
  <Teleport to="body">
    <Transition name="sheet" @after-enter="clean" @after-leave="clean">
      <div v-if="open" ref="backdropEl" class="backdrop" @click.self="emit('close')">
        <div ref="sheetEl" class="sheet" :class="{ plain }" role="dialog" aria-modal="true">
          <div class="grip" @pointerdown="grab" @pointermove="pull" @pointerup="letGo" @pointercancel="letGo">
            <div class="handle" />
            <header v-if="!plain">
              <h2>{{ title }}</h2>
              <button class="close" aria-label="关闭" @click="emit('close')"><Icon name="close" /></button>
            </header>
          </div>
          <div class="body">
            <slot />
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.backdrop {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  background: rgba(34, 29, 51, 0.42);
  -webkit-backdrop-filter: blur(2px);
  backdrop-filter: blur(2px);
}

.sheet {
  width: 100%;
  max-width: 560px;
  max-height: 90dvh;
  display: flex;
  flex-direction: column;
  border-radius: 26px 26px 0 0;
  background-color: var(--paper);
  background-image:
    linear-gradient(rgba(150, 130, 100, 0.08) 1px, transparent 1px),
    linear-gradient(90deg, rgba(150, 130, 100, 0.08) 1px, transparent 1px);
  background-size: 24px 24px;
  box-shadow: 0 -12px 40px rgba(34, 29, 51, 0.25);
}

.grip {
  flex: none;
  touch-action: none;
  cursor: grab;
  user-select: none;
  -webkit-user-select: none;
}

.plain .grip {
  padding-bottom: 6px;
}

.handle {
  width: 42px;
  height: 5px;
  margin: 9px auto 0;
  border-radius: 3px;
  background: var(--line-strong);
}

header {
  display: flex;
  align-items: center;
  padding: 8px 10px 6px 20px;
}

h2 {
  flex: 1;
  font-size: 18px;
  font-weight: 900;
  letter-spacing: 0.24em;
}

.close {
  width: 40px;
  height: 40px;
  border: none;
  background: none;
  color: var(--muted);
}

.body {
  overflow-y: auto;
  padding: 6px 18px calc(var(--safe-bottom) + 22px);
}

.plain .body {
  padding-top: 12px;
}

.sheet-enter-active {
  transition: opacity 0.35s;
}

.sheet-leave-active {
  transition: opacity 0.28s;
}

.sheet-enter-active .sheet {
  transition: transform 0.5s var(--ease-sheet);
}

.sheet-leave-active .sheet {
  transition: transform 0.28s var(--ease-sheet);
}

.sheet-enter-from,
.sheet-leave-to {
  opacity: 0;
}

.sheet-enter-from .sheet,
.sheet-leave-to .sheet {
  transform: translateY(100%);
}
</style>
