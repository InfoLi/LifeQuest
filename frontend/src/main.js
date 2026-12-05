import { createApp } from 'vue'
import App from './App.vue'
import { router } from './router'
import { initSfx } from './sfx'
import './style.css'

createApp(App).use(router).mount('#app')
initSfx()
// iOS Safari only applies :active (our press feedback) when a touch listener exists.
document.addEventListener('touchstart', () => {}, { passive: true })

if ('serviceWorker' in navigator && import.meta.env.PROD) {
  window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js').catch(() => {}))
}
