<script setup>
import { onMounted, onUnmounted } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { isAuthenticated, isAdmin, signOut } from '../auth'
import { showNotice } from '../notice'

const props = defineProps({ open: Boolean })
const emit = defineEmits(['close'])
const router = useRouter()

function onKeydown(e) {
  if (e.key === 'Escape' && props.open) emit('close')
}
onMounted(() => document.addEventListener('keydown', onKeydown))
onUnmounted(() => document.removeEventListener('keydown', onKeydown))

async function handleLogout() {
  await signOut()
  emit('close')
  showNotice('Вы вышли из аккаунта')
  router.push('/login')
}
</script>

<template>
  <div class="overlay" :class="{ open }" @click="emit('close')"></div>

  <aside id="side-menu" class="drawer" :class="{ open }" aria-label="Меню">
    <div class="drawer-head">
      <span class="drawer-title">Меню</span>
      <button class="drawer-close" type="button" aria-label="Закрыть меню" @click="emit('close')">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
      </button>
    </div>

    <ul class="nav">
      <li>
        <RouterLink to="/profile" class="nav-item" @click="emit('close')">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4" /><path d="M4 20c0-4 3.5-6 8-6s8 2 8 6" /></svg>
          Мой профиль
        </RouterLink>
      </li>
      <li>
        <RouterLink to="/" class="nav-item" @click="emit('close')">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h11a3 3 0 0 1 3 3v11H7a3 3 0 0 1-3-3V5z" /><path d="M8 9h6M8 13h6" /></svg>
          Рецепты
        </RouterLink>
      </li>
      <li v-if="isAuthenticated">
        <RouterLink to="/recipes/new" class="nav-item" @click="emit('close')">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 8v8M8 12h8" /></svg>
          Создать рецепт
        </RouterLink>
      </li>
      <li v-if="isAuthenticated">
        <RouterLink to="/diet" class="nav-item" @click="emit('close')">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="5" width="16" height="15" rx="3" /><path d="M4 10h16M9 3v4M15 3v4" /></svg>
          Рацион с ИИ
        </RouterLink>
      </li>
      <li v-if="isAdmin">
        <RouterLink to="/admin" class="nav-item" @click="emit('close')">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6l8-3z" /></svg>
          Администрирование
        </RouterLink>
      </li>
    </ul>

    <div v-if="isAuthenticated" class="nav-bottom">
      <button class="nav-item" type="button" @click="handleLogout">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4" /><path d="M16 8l4 4-4 4M20 12H9" /></svg>
        Выйти
      </button>
    </div>
  </aside>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: 10;
  background: rgba(64, 31, 26, 0.45);
  opacity: 0;
  visibility: hidden;
  transition: opacity 0.25s ease, visibility 0.25s;
}
.overlay.open { opacity: 1; visibility: visible; }

.drawer {
  position: fixed;
  top: 0;
  bottom: 0;
  left: 0;
  z-index: 11;
  width: 17rem;
  display: flex;
  flex-direction: column;
  background: var(--caramel);
  color: var(--offwhite);
  border-radius: 0 var(--radius-block) var(--radius-block) 0;
  padding: 1.25rem 1rem;
  transform: translateX(-100%);
  visibility: hidden;
  transition: transform 0.25s ease, visibility 0.25s;
}
.drawer.open { transform: translateX(0); visibility: visible; }

.drawer-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 0.5rem 1rem 0.9rem;
}
.drawer-title { font-family: var(--font-head); font-size: 1.3rem; font-weight: 700; }
.drawer-close {
  width: 2.5rem;
  height: 2.5rem;
  border: none;
  border-radius: 50%;
  background: none;
  color: var(--offwhite);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.drawer-close:hover { background: rgba(252, 251, 247, 0.15); }
.drawer-close .icon { width: 1.4rem; height: 1.4rem; }

.nav { list-style: none; display: flex; flex-direction: column; gap: 0.25rem; }

.nav-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  padding: 0.75rem 0.9rem;
  border: none;
  border-radius: var(--radius-btn);
  background: none;
  color: var(--offwhite);
  font-size: 1rem;
  font-weight: 500;
  text-align: left;
  cursor: pointer;
  transition: background 0.15s ease;
}
.nav-item:hover { background: rgba(252, 251, 247, 0.12); }
.nav-item.router-link-exact-active { background: rgba(252, 251, 247, 0.2); font-weight: 600; }

.nav-bottom {
  margin-top: auto;
  padding-top: 0.75rem;
  border-top: 1px solid rgba(252, 251, 247, 0.25);
}
</style>