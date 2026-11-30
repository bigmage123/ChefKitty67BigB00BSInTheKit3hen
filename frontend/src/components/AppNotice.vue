<script setup>
import { notice, hideNotice } from '../notice'
</script>

<template>
  <Transition name="notice">
    <div v-if="notice.text" class="notice" role="status">
      <span>{{ notice.text }}</span>
      <button type="button" aria-label="Закрыть сообщение" @click="hideNotice">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
      </button>
    </div>
  </Transition>
</template>

<style scoped>
.notice {
  position: fixed;
  top: 1.25rem;
  left: 50%;
  transform: translateX(-50%);
  z-index: 20;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  max-width: calc(100vw - 2rem);
  padding: 0.8rem 0.9rem 0.8rem 1.5rem;
  background: var(--brown-dark);
  color: var(--offwhite);
  border-radius: var(--radius-btn);
  box-shadow: 0 0.5rem 1.25rem rgba(64, 31, 26, 0.35);
  font-weight: 600;
}
.notice button {
  width: 1.9rem;
  height: 1.9rem;
  flex-shrink: 0;
  border: none;
  border-radius: 50%;
  background: none;
  color: inherit;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.notice button:hover { background: rgba(252, 251, 247, 0.2); }
.notice .icon { width: 1rem; height: 1rem; stroke-width: 2.2; }

.notice-enter-active,
.notice-leave-active { transition: opacity 0.25s ease, top 0.25s ease; }
.notice-enter-from,
.notice-leave-to { opacity: 0; top: 0; }
</style>