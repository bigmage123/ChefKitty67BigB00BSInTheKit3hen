<script setup>
import { RouterLink } from 'vue-router'

defineProps({
  recipe: { type: Object, required: true },
})
</script>

<template>
  <RouterLink :to="`/recipes/${recipe.id}`" class="recipe-card">
    <div>
      <h3>{{ recipe.title }}</h3>
      <span v-if="recipe.cuisine" class="cuisine">{{ recipe.cuisine.name }}</span>
    </div>
    <div class="meta">
      <span class="meta-time">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg>
        {{ recipe.cooking_time }} мин
      </span>
      <span class="difficulty" :aria-label="`Сложность ${recipe.difficulty} из 5`">
        <span class="difficulty-label">Сложность</span>
        <span v-for="n in 5" :key="n" class="dot" :class="{ on: n <= recipe.difficulty }"></span>
      </span>
    </div>
  </RouterLink>
</template>

<style scoped>
.recipe-card {
  background: var(--brown-dark);
  color: var(--offwhite);
  border-radius: var(--radius-card);
  padding: 1.4rem 1.5rem;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.25rem;
  min-height: 11rem;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.recipe-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 0.5rem 1rem rgba(64, 31, 26, 0.25);
}
.recipe-card h3 { font-size: 1.4rem; overflow-wrap: anywhere; }
.cuisine {
  display: inline-block;
  margin-top: 0.6rem;
  padding: 0.1rem 0.8rem;
  border: 1.5px solid var(--orange);
  border-radius: var(--radius-btn);
  color: var(--orange);
  font-size: 0.85rem;
  font-weight: 600;
}
.meta { display: flex; flex-direction: column; gap: 0.45rem; font-size: 0.95rem; }
.meta-time, .difficulty { display: flex; align-items: center; gap: 0.4rem; white-space: nowrap; }
.difficulty { gap: 0.3rem; }
.difficulty-label { font-size: 0.9rem; margin-right: 0.3rem; }
.dot { width: 0.65rem; height: 0.65rem; border-radius: 50%; border: 1.5px solid var(--orange); }
.dot.on { background: var(--orange); }
</style>