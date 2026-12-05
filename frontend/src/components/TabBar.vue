<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { store } from '../store'
import Icon from './Icon.vue'

const route = useRoute()
const badges = computed(() => store.state?.player?.badges || {})
const TABS = computed(() => [
  { to: '/', icon: 'home', label: '主页', match: ['/', '/quests'] },
  { to: '/calendar', icon: 'calendar', label: '日历', match: ['/calendar'] },
  { to: '/supply', icon: 'pack', label: '秘匣', match: ['/supply'], badge: badges.value.packs },
  { to: '/bag', icon: 'bag', label: '背包', match: ['/bag'] },
  {
    to: '/me',
    icon: 'user',
    label: '角色',
    match: ['/me', '/trophies', '/shop', '/story', '/sidequests'],
    badge: (badges.value.achievements || 0) + (badges.value.story || 0) + (badges.value.sidequests || 0),
  },
])
const active = computed(() => TABS.value.findIndex((t) => t.match.includes(route.path)))
</script>

<template>
  <nav class="tabbar" :style="{ '--i': active }">
    <span v-if="active >= 0" class="ind" />
    <RouterLink v-for="t in TABS" :key="t.to" :to="t.to" class="tab" :class="{ on: t.match.includes(route.path) }">
      <span class="ic">
        <Icon :name="t.icon" :size="23" />
        <span v-if="t.badge" class="badge">{{ t.badge > 99 ? '99+' : t.badge }}</span>
      </span>
      <span class="label">{{ t.label }}</span>
    </RouterLink>
  </nav>
</template>

<style scoped>
.tabbar {
  position: fixed;
  left: 50%;
  bottom: calc(var(--safe-bottom) + 12px);
  transform: translateX(-50%);
  z-index: 40;
  width: min(calc(100% - 28px), 520px);
  height: 62px;
  display: flex;
  align-items: center;
  padding: 0 6px;
  border-radius: 32px;
  background: var(--ink);
  box-shadow: 0 10px 28px rgba(34, 29, 51, 0.35);
}

.tab {
  flex: 1;
  height: 52px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1px;
  position: relative;
  z-index: 1;
  border-radius: 26px;
  color: #9d96b0;
  text-decoration: none;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.1em;
  transition: color 0.25s;
}

.tab.on {
  color: var(--gold-2);
}

/* the highlight pill glides to the active tab */
.ind {
  position: absolute;
  left: 6px;
  top: 5px;
  width: calc((100% - 12px) / 5);
  height: 52px;
  border-radius: 26px;
  background: rgba(242, 196, 90, 0.12);
  box-shadow: inset 0 0 0 1.5px rgba(242, 196, 90, 0.45);
  transform: translateX(calc(var(--i) * 100%));
  transition: transform 0.55s cubic-bezier(0.3, 1.35, 0.5, 1);
  pointer-events: none;
}

.ic {
  position: relative;
  display: flex;
  transition: transform 0.4s var(--spring);
}

.tab:active .ic {
  transform: scale(0.86);
  transition-duration: 0.08s;
}

.tab.on .ic {
  animation: hop 0.5s var(--spring);
}

@keyframes hop {
  40% {
    transform: translateY(-4px) scale(1.12);
  }
}

.badge {
  top: -7px;
  right: -12px;
  border-color: var(--ink);
}
</style>
