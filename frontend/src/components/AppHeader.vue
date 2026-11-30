<script setup>
import { RouterLink } from 'vue-router'
import { isAuthenticated, userName } from '../auth'

defineProps({
  menuOpen: Boolean,
  hideMenu: Boolean,
})
defineEmits(['open-menu'])
</script>

<template>
  <header class="header">
    <div class="header-inner">
      <div class="header-left">
        <button
          v-if="!hideMenu"
          class="burger"
          type="button"
          aria-label="Открыть меню"
          :aria-expanded="menuOpen"
          aria-controls="side-menu"
          @click="$emit('open-menu')"
        >
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 7h16M4 12h16M4 17h16" />
          </svg>
        </button>

        <RouterLink to="/" class="logo">
          <!-- Лого иконка -->
          <svg class="logo-icon" viewBox="0 0 58 56" aria-hidden="true">
            <path d="M13 34 L11 21 L23 28 Z" />
            <path d="M45 34 L47 21 L35 28 Z" />
            <ellipse cx="29" cy="38" rx="17" ry="13" />
            <path class="no-fill" d="M13 41 L6 39.5 M13 44.5 L6.5 46.5 M45 41 L52 39.5 M45 44.5 L51.5 46.5" />
            <path class="no-fill" d="M20.5 39 Q23.5 34.5 26.5 39" />
            <path class="no-fill" d="M31.5 39 Q34.5 34.5 37.5 39" />
            <path class="solid" d="M27.6 42 L30.4 42 L29 43.7 Z" />
            <path class="no-fill" d="M29 43.7 Q29 47 25.5 46.8 M29 43.7 Q29 47 32.5 46.8" />
            <path d="M21 24 C14.5 23 14 13 20.5 12 C20 5.5 27.5 4 29 8.5 C30.5 4 38 5.5 37.5 12 C44 13 43.5 23 37 24 Z" />
            <rect x="21" y="22" width="16" height="7" rx="2" />
          </svg>
          <span class="logo-title">Котёнок-поварёнок</span>
        </RouterLink>
      </div>

      <div class="header-actions">
        <RouterLink v-if="isAuthenticated" to="/profile" class="user-link">
          {{ userName || 'Профиль' }}
        </RouterLink>
        <template v-else>
          <RouterLink to="/login" class="btn-link">Войти</RouterLink>
          <RouterLink to="/register" class="btn btn-outline">Регистрация</RouterLink>
        </template>
      </div>
    </div>
  </header>
</template>

<style scoped>
.header {
  background: var(--orange);
  color: var(--offwhite);
  border-radius: 0 0 var(--radius-block) var(--radius-block);
  padding: 0.9rem 2rem;
}
.header-inner {
  max-width: var(--page-max);
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}
.header-left { display: flex; align-items: center; gap: 1rem; }

.burger {
  width: 2.75rem;
  height: 2.75rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: none;
  border: none;
  border-radius: 50%;
  color: var(--offwhite);
  cursor: pointer;
  transition: background 0.15s ease;
}
.burger:hover { background: rgba(252, 251, 247, 0.22); }
.burger .icon { width: 1.7rem; height: 1.7rem; stroke-width: 2.2; }

.logo { display: flex; align-items: center; gap: 0.75rem; color: var(--offwhite); }
.logo-icon { width: 3.4rem; height: 3.3rem; }
.logo-icon * {
  fill: var(--orange);
  stroke: currentColor;
  stroke-width: 1.7;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.logo-icon .no-fill { fill: none; }
.logo-icon .solid { fill: currentColor; }
.logo-title { font-family: var(--font-head); font-weight: 700; font-size: 1.9rem; line-height: 1.1; }

.header-actions { display: flex; align-items: center; gap: 0.75rem; }
.user-link {
  color: var(--text);
  font-weight: 600;
  padding: 0.5rem 0.9rem;
  border-radius: var(--radius-btn);
}
.user-link:hover { background: rgba(64, 31, 26, 0.08); }
</style>