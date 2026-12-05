<script setup>
import { computed, ref } from 'vue'
import { ackNotices, store } from '../store'
import { EVENT_STYLE } from '../constants'
import Icon from './Icon.vue'

const MAX = 8
const busy = ref(false)
const notices = computed(() => store.state?.notices || [])
const shown = computed(() => notices.value.slice(-MAX))
const hidden = computed(() => notices.value.length - shown.value.length)
const visible = computed(() => notices.value.length > 0 && store.effects.length === 0 && !store.opening)
const fell = computed(() => notices.value.some((n) => n.kind === 'death'))

async function confirm() {
  busy.value = true
  try {
    await ackNotices(notices.value.map((n) => n.id))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <Transition name="fade">
    <div v-if="visible" class="overlay">
      <div class="mat modal-mat">
        <div class="modal linen ink-frame" :class="{ fell }">
          <div class="head">
            <span class="ic"><Icon :name="fell ? 'skull' : 'clock'" :size="18" /></span>
            <div>
              <div class="eyebrow">{{ fell ? 'CRITICAL' : 'BATTLE REPORT' }}</div>
              <h3>{{ fell ? '重伤撤退' : '战况结算' }}</h3>
            </div>
          </div>
          <p v-if="hidden > 0" class="more">另有更早的 {{ hidden }} 条战况结算</p>
          <ul>
            <li v-for="n in shown" :key="n.id">
              <span class="dot" :style="{ background: (EVENT_STYLE[n.kind] || EVENT_STYLE.system).color }" />
              <span>{{ n.text }}</span>
            </li>
          </ul>
          <button class="btn block" :class="{ gold: !fell }" :disabled="busy" @click="confirm">{{ fell ? '重返前线' : '确 认' }}</button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: 60;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  background: rgba(34, 29, 51, 0.5);
  -webkit-backdrop-filter: blur(3px);
  backdrop-filter: blur(3px);
}

.modal-mat {
  width: 100%;
  max-width: 420px;
}

.modal {
  display: flex;
  flex-direction: column;
  max-height: calc(100dvh - 80px);
  padding: 18px;
}

.head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.ic {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--ink);
  color: var(--gold-2);
}

.fell .ic {
  background: var(--red);
  color: #fff;
}

.eyebrow {
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.3em;
  color: var(--muted);
}

h3 {
  font-size: 19px;
  font-weight: 900;
  letter-spacing: 0.2em;
}

.more {
  margin: 0 0 8px;
  font-size: 12px;
  color: var(--muted);
}

ul {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  margin: 0 0 16px;
  padding: 0;
  list-style: none;
}

.modal li {
  display: flex;
  gap: 10px;
  padding: 9px 0;
  font-size: 14px;
  line-height: 1.55;
  border-top: 1.5px dashed var(--line-strong);
}

.modal li:first-child {
  border-top: none;
}

.dot {
  flex: none;
  width: 8px;
  height: 8px;
  margin-top: 7px;
  border-radius: 50%;
}
</style>
