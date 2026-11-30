<script setup>
import { RouterLink } from 'vue-router'
</script>

<template>
  <main class="nf-page">
    <section class="nf-card">
      <p class="nf-code">404</p>
      <h1>Такой страницы нет</h1>
      <p>Возможно, адрес введён с ошибкой, а рецепт мог быть удалён. Мурзик всё обыскал, но ничего не нашёл :(</p>
      <RouterLink to="/" class="btn btn-neutral">На главную</RouterLink>
    </section>
  </main>
</template>

<style scoped>
.nf-page {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 2rem;
}
.nf-card {
  background: var(--green-light);
  border-radius: var(--radius-block);
  padding: 3rem 2.75rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 1rem;
}
.nf-code {
  font-family: var(--font-head);
  font-weight: 700;
  font-size: 5rem;
  line-height: 1;
  color: var(--caramel-dark);
}
.nf-card h1 { font-size: 2.3rem; }
.nf-card p { max-width: 36rem; font-size: 1.1rem; }
.nf-card .btn { margin-top: 0.75rem; }
</style>