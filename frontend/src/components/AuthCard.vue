<script setup>
defineProps({ title: { type: String, required: true } })
</script>

<template>
  <main class="ac-page">
    <div class="ac-card">
      <h1 class="ac-title">{{ title }}</h1>
      <slot />
      <p v-if="$slots.footer" class="ac-footer"><slot name="footer" /></p>
    </div>
  </main>
</template>

<style>
.ac-page {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 2.5rem 2rem 3rem;
  display: flex;
  justify-content: center;
}
.ac-card {
  width: 100%;
  max-width: 38rem;
  border-radius: var(--radius-block);
  overflow: hidden;
  background: var(--form-bg);
  color: var(--offwhite);
}
.ac-title {
  background: var(--accent);
  text-align: center;
  font-size: 2.3rem;
  padding: 1rem 1.5rem;
}

/* Форма внутри карточки */
.ac-form {
  padding: 2.25rem 2.75rem 2.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.4rem;
}
.ac-field { display: flex; flex-direction: column; gap: 0.4rem; }
.ac-field label { font-size: 1.05rem; }
.ac-field input {
  width: 100%;
  padding: 0.7rem 1.1rem;
  border: 2px solid transparent;
  border-radius: var(--radius-card);
  background: var(--offwhite);
  color: var(--text);
  font-size: 1rem;
  outline: none;
}
.ac-field input:focus { border-color: var(--orange); }
.ac-field input.invalid { border-color: #ffb59e; }
.ac-error { color: #ffb59e; font-size: 0.95rem; font-weight: 600; }
.ac-btn {
  width: 100%;
  background: var(--orange);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.ac-info {
  padding: 0.9rem 1.25rem;
  background: rgba(252, 251, 247, 0.12);
  border-radius: var(--radius-card);
  font-size: 1rem;
}

/* Сообщение по центру (результат подтверждения и т. п.) */
.ac-text {
  padding: 2.5rem 2.75rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  text-align: center;
  font-size: 1.1rem;
}
.ac-text-title { font-family: var(--font-head); font-size: 1.6rem; font-weight: 700; }

/* Нижняя полоса */
.ac-footer {
  background: var(--accent);
  text-align: center;
  font-size: 1.2rem;
  padding: 1.5rem 1rem 1.75rem;
}
.ac-footer a { text-decoration: underline; }
.ac-footer a:hover { opacity: 0.85; }
</style>