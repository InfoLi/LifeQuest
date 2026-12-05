<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { loadMeta, loadSession, store, toast } from '../store'
import PixelSprite from '../components/PixelSprite.vue'

const router = useRouter()
const name = ref('')
const weapon = ref('one_handed')
const busy = ref(false)

onMounted(() => loadMeta().catch((e) => toast(e.message, 'error')))

async function submit() {
  if (!name.value.trim()) return toast('请输入角色名', 'error')
  busy.value = true
  try {
    await api('POST', '/api/player', { name: name.value.trim(), weapon: weapon.value })
    await loadSession()
    router.replace('/')
  } catch (e) {
    toast(e.message, 'error')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="page create">
    <div class="intro">
      <div class="sub">AINCRAD · FLOOR 1</div>
      <h1>登录角色</h1>
      <p>起始之城镇的转移门已亮起微光。刻下你的名号，执起最初的兵刃。</p>
    </div>

    <form class="mat" @submit.prevent="submit">
      <div class="box linen ink-frame">
        <div class="field">
          <label>剑士名号</label>
          <input v-model="name" class="input" maxlength="40" placeholder="输入角色名" />
        </div>

        <div class="field">
          <label>初始兵刃</label>
          <div v-if="store.meta" class="weapons">
            <button v-for="w in store.meta.weapons" :key="w.key" type="button" class="weapon" :class="{ on: weapon === w.key }" @click="weapon = w.key">
              <span class="art"><PixelSprite :base="w.key" :rarity="weapon === w.key ? 'SR' : 'N'" :seed="2" :size="52" /></span>
              <b>{{ w.name }}</b>
              <small>{{ w.moves[0] }}</small>
            </button>
          </div>
        </div>

        <button class="btn gold block" :disabled="busy">踏入艾恩葛朗特</button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.create {
  padding-bottom: 40px;
}

.intro {
  margin: 20px 4px 18px;
}

.intro h1 {
  margin-top: 2px;
  font-size: 28px;
  font-weight: 900;
  letter-spacing: 0.3em;
}

.intro .sub {
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.35em;
  color: var(--gold);
}

.intro p {
  margin: 8px 0 0;
  color: var(--muted);
  font-size: 14px;
}

.box {
  padding: 18px 16px;
}

.weapons {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.weapon {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 10px 4px 8px;
  border-radius: 14px;
  border: 1.5px solid var(--line);
  background: #fff;
  color: var(--ink);
  transition: all 0.15s;
}

.weapon .art {
  width: 64px;
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  background: var(--paper-2);
  margin-bottom: 4px;
}

.weapon b {
  font-size: 13px;
  font-weight: 900;
}

.weapon small {
  font-size: 11px;
  color: var(--muted);
}

.weapon.on {
  border-color: var(--ink);
  box-shadow: 0 0 0 2px var(--ink);
}

.weapon.on .art {
  background: linear-gradient(180deg, #2b2457, #6a55c2);
}
</style>
