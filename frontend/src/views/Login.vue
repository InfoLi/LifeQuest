<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { loadSession, toast } from '../store'
import PixelSprite from '../components/PixelSprite.vue'

const router = useRouter()
const password = ref('')
const busy = ref(false)

async function submit() {
  if (!password.value) return
  busy.value = true
  try {
    await api('POST', '/api/login', { password: password.value })
    const s = await loadSession()
    router.replace(s.has_player ? '/' : '/create')
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="wrap">
    <div class="logo">
      <div class="badge-art"><PixelSprite base="one_handed" rarity="SSR" :seed="4" :size="92" /></div>
      <div class="brand big">LIFE <b>QUEST</b></div>
      <p>剑光所向，踏破百层浮游城</p>
    </div>
    <form class="mat" @submit.prevent="submit">
      <div class="box linen ink-frame">
        <div class="field">
          <label>通行口令</label>
          <input v-model="password" type="password" class="input" autocomplete="current-password" placeholder="输入口令" autofocus />
        </div>
        <button class="btn gold block" :disabled="busy || !password">LINK START</button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.wrap {
  min-height: 100dvh;
  max-width: 420px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 24px 22px 80px;
}

.logo {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 26px;
}

.badge-art {
  width: 128px;
  height: 128px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 28px;
  border: 3px solid var(--ink);
  background: linear-gradient(180deg, #2b2457, #6a55c2);
  box-shadow: 0 0 0 6px #efe7d7, 0 14px 30px rgba(34, 29, 51, 0.25);
  margin-bottom: 22px;
}

.big {
  font-size: 26px;
}

p {
  margin: 6px 0 0;
  color: var(--muted);
  font-weight: 700;
  letter-spacing: 0.2em;
  font-size: 13px;
}

.box {
  padding: 18px;
}
</style>
