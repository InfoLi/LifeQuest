<script setup>
import { onBeforeUnmount, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { setAuthHandlers } from './api'
import { loadState, store } from './store'
import EffectLayer from './components/EffectLayer.vue'
import NoticeModal from './components/NoticeModal.vue'
import PackOpen from './components/PackOpen.vue'
import TabBar from './components/TabBar.vue'

const route = useRoute()
const router = useRouter()

setAuthHandlers({
  unauthorized() {
    store.session = { logged_in: false, has_player: false }
    if (route.path !== '/login') router.replace('/login')
  },
  noPlayer() {
    store.session = { logged_in: true, has_player: false }
    if (route.path !== '/create') router.replace('/create')
  },
})

// Coming back to the app (e.g. the next morning) refreshes state, which also runs settlement.
function onVisible() {
  if (document.visibilityState === 'visible' && store.session?.has_player) loadState().catch(() => {})
}
onMounted(() => document.addEventListener('visibilitychange', onVisible))
onBeforeUnmount(() => document.removeEventListener('visibilitychange', onVisible))
</script>

<template>
  <RouterView v-slot="{ Component }">
    <Transition name="page" mode="out-in">
      <component :is="Component" />
    </Transition>
  </RouterView>
  <TabBar v-if="store.session?.has_player && !route.meta.bare" />
  <EffectLayer />
  <NoticeModal v-if="store.session?.has_player" />
  <PackOpen />
  <div class="toasts">
    <TransitionGroup name="toast">
      <div v-for="t in store.toasts" :key="t.id" class="toast" :class="t.type">{{ t.text }}</div>
    </TransitionGroup>
  </div>
</template>

<style>
.toasts {
  position: fixed;
  left: 0;
  right: 0;
  top: calc(var(--safe-top) + 12px);
  z-index: 90;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  pointer-events: none;
}

.toast {
  max-width: 88%;
  padding: 9px 18px;
  border-radius: 999px;
  background: var(--ink);
  color: #fff;
  font-size: 14px;
  font-weight: 700;
  box-shadow: 0 8px 24px rgba(34, 29, 51, 0.3);
}

.toast.error {
  background: var(--red);
}

.toast-enter-active {
  transition: transform 0.5s var(--spring), opacity 0.2s;
}

.toast-leave-active {
  transition: transform 0.25s ease-in, opacity 0.25s;
}

.toast-enter-from {
  opacity: 0;
  transform: translateY(-18px) scale(0.85);
}

.toast-leave-to {
  opacity: 0;
  transform: translateY(-8px) scale(0.95);
}

.toast-move {
  transition: transform 0.35s var(--ease-out);
}
</style>
