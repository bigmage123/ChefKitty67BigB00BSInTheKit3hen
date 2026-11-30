<script setup>
import { RouterLink, useRoute } from 'vue-router'

const route = useRoute()
</script>

<template>
  <main class="placeholder-page">
    <section class="placeholder-card">
      <h1>{{ route.meta.title }}</h1>
      <p>Эта страница ещё в разработке.</p>
      <RouterLink to="/" class="btn btn-neutral">На главную</RouterLink>
    </section>
  </main>
</template>

<style scoped>
.placeholder-page {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 2rem;
}
.placeholder-card {
  background: var(--green-light);
  border-radius: var(--radius-block);
  padding: 2.5rem 2.75rem;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 1rem;
}
.placeholder-card h1 { font-size: 2.3rem; }
.placeholder-card p { font-size: 1.1rem; }
</style>