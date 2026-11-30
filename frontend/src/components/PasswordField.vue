<script setup>
import { ref } from 'vue'

defineProps({
  modelValue: { type: String, default: '' },
  id: { type: String, required: true },
  label: { type: String, required: true },
  autocomplete: { type: String, default: 'new-password' },
  error: { type: String, default: '' },
})
defineEmits(['update:modelValue'])

const show = ref(false)
</script>

<template>
  <div class="pf">
    <label :for="id">{{ label }}</label>
    <div class="pf-wrap">
      <input
        :id="id"
        :value="modelValue"
        :type="show ? 'text' : 'password'"
        :autocomplete="autocomplete"
        :class="{ invalid: error }"
        @input="$emit('update:modelValue', $event.target.value)"
      />
      <button
        class="pf-eye"
        type="button"
        :aria-label="show ? 'Скрыть пароль' : 'Показать пароль'"
        @click="show = !show"
      >
        <svg v-if="show" class="icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" />
          <circle cx="12" cy="12" r="3" />
        </svg>
        <svg v-else class="icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M3 10c3 4.5 15 4.5 18 0" />
          <path d="M7 14.5l-1.5 2.5M12 15.5V18.5M17 14.5l1.5 2.5" />
        </svg>
      </button>
    </div>
    <p v-if="error" class="pf-error">{{ error }}</p>
  </div>
</template>

<style scoped>
.pf { display: flex; flex-direction: column; gap: 0.4rem; }
.pf label { font-size: 1.05rem; }
.pf-wrap { position: relative; }
.pf-wrap input {
  width: 100%;
  padding: 0.7rem 3rem 0.7rem 1.1rem;
  border: 2px solid transparent;
  border-radius: var(--radius-card);
  background: var(--offwhite);
  color: var(--text);
  font-size: 1rem;
  outline: none;
}
.pf-wrap input:focus { border-color: var(--orange); }
.pf-wrap input.invalid { border-color: #ffb59e; }
.pf-eye {
  position: absolute;
  top: 50%;
  right: 0.5rem;
  transform: translateY(-50%);
  width: 2.2rem;
  height: 2.2rem;
  border: none;
  border-radius: 50%;
  background: none;
  color: var(--text);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.pf-eye:hover { background: rgba(64, 31, 26, 0.1); }
.pf-eye .icon { width: 1.3rem; height: 1.3rem; }
.pf-error { color: #ffb59e; font-size: 0.95rem; font-weight: 600; }
</style>