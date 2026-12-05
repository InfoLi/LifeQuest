import { createRouter, createWebHistory } from 'vue-router'
import { loadSession, store } from './store'

const routes = [
  { path: '/login', component: () => import('./views/Login.vue'), meta: { public: true, bare: true } },
  { path: '/create', component: () => import('./views/Create.vue'), meta: { bare: true } },
  { path: '/', component: () => import('./views/Home.vue') },
  { path: '/quests', component: () => import('./views/Quests.vue') },
  { path: '/calendar', component: () => import('./views/Calendar.vue') },
  { path: '/supply', component: () => import('./views/Supply.vue') },
  { path: '/bag', component: () => import('./views/Bag.vue') },
  { path: '/me', component: () => import('./views/Character.vue') },
  { path: '/story', component: () => import('./views/Chronicle.vue') },
  { path: '/sidequests', component: () => import('./views/SideQuests.vue') },
  { path: '/trophies', component: () => import('./views/Trophies.vue') },
  { path: '/shop', component: () => import('./views/Shop.vue') },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
  // wait for the old page to fade out before jumping, so the jump is never seen
  scrollBehavior: (to, from, saved) => new Promise((resolve) => setTimeout(() => resolve(saved || { top: 0 }), 110)),
})

router.beforeEach(async (to) => {
  if (!store.session) {
    try {
      await loadSession()
    } catch {
      store.session = { logged_in: false, has_player: false }
    }
  }
  const { logged_in, has_player } = store.session
  if (!logged_in) return to.path === '/login' ? true : '/login'
  if (!has_player) return to.path === '/create' ? true : '/create'
  if (to.path === '/login' || to.path === '/create') return '/'
  return true
})
