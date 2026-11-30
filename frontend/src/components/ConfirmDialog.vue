<script setup>
import { watch, onUnmounted } from 'vue'

const props = defineProps({
  open: Boolean,
  title: { type: String, default: '' },
  text: { type: String, default: '' },
  confirmText: { type: String, default: 'Подтвердить' },
  cancelText: { type: String, default: 'Отмена' },
  loading: Boolean,
})
const emit = defineEmits(['confirm', 'cancel'])

function onKeydown(e) {
  if (e.key === 'Escape' && !props.loading) emit('cancel')
}

// Слушаем Esc только пока окно открыто
watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) document.addEventListener('keydown', onKeydown)
    else document.removeEventListener('keydown', onKeydown)
  },
  { immediate: true },
)
onUnmounted(() => document.removeEventListener('keydown', onKeydown))

function onBackdrop() {
  if (!props.loading) emit('cancel')
}
</script>

<template>
  <Transition name="dialog">
    <div v-if="open" class="backdrop" @click.self="onBackdrop">
      <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title">
        <h2 id="dialog-title">{{ title }}</h2>
        <p v-if="text">{{ text }}</p>
        <div class="dialog-actions">
          <button class="btn btn-cancel" type="button" :disabled="loading" @click="emit('cancel')">
            {{ cancelText }}
          </button>
          <button class="btn btn-confirm" type="button" :disabled="loading" @click="emit('confirm')">
            {{ confirmText }}
          </button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.backdrop {
  position: fixed;
  inset: 0;
  z-index: 15;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
  background: rgba(64, 31, 26, 0.5);
}
.dialog {
  width: 100%;
  max-width: 28rem;
  background: var(--offwhite);
  color: var(--text);
  border-radius: var(--radius-block);
  padding: 2rem 2.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
  box-shadow: 0 1rem 2.5rem rgba(64, 31, 26, 0.4);
}
.dialog h2 { font-size: 1.5rem; overflow-wrap: anywhere; }
.dialog p { font-size: 1.05rem; }
.dialog-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  margin-top: 0.75rem;
}

.dialog-enter-active,
.dialog-leave-active { transition: opacity 0.2s ease; }
.dialog-enter-from,
.dialog-leave-to { opacity: 0; }
</style>