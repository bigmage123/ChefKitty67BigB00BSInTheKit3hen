<script setup>
import { computed } from 'vue'

const props = defineProps({
  page: { type: Number, required: true },
  pages: { type: Number, required: true },
})
const emit = defineEmits(['change'])

const items = computed(() => {
  const total = props.pages
  const cur = props.page
  if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1)

  const nums = [...new Set([1, total, cur - 1, cur, cur + 1])]
    .filter((n) => n >= 1 && n <= total)
    .sort((a, b) => a - b)

  const result = []
  nums.forEach((n, i) => {
    if (i > 0 && n - nums[i - 1] > 1) result.push('…')
    result.push(n)
  })
  return result
})

function go(p) {
  if (p >= 1 && p <= props.pages && p !== props.page) emit('change', p)
}
</script>

<template>
  <nav v-if="pages > 1" class="pagination" aria-label="Страницы">
    <button class="page-btn" type="button" :disabled="page === 1" @click="go(page - 1)">
      <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6" /></svg>
      Назад
    </button>

    <template v-for="(item, i) in items" :key="i">
      <span v-if="item === '…'" class="dots">…</span>
      <button
        v-else
        class="page-btn"
        :class="{ current: item === page }"
        type="button"
        :aria-current="item === page ? 'page' : undefined"
        @click="go(item)"
      >
        {{ item }}
      </button>
    </template>

    <button class="page-btn" type="button" :disabled="page === pages" @click="go(page + 1)">
      Вперёд
      <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6" /></svg>
    </button>
  </nav>
</template>

<style scoped>
.pagination { display: flex; justify-content: center; align-items: center; gap: 0.35rem; flex-wrap: wrap; }
.page-btn {
  min-width: 2.6rem;
  height: 2.6rem;
  padding: 0 0.9rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.3rem;
  border: none;
  border-radius: var(--radius-btn);
  background: none;
  color: var(--text);
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s ease;
}
.page-btn:hover:not(:disabled) { background: var(--green-light); }
.page-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.page-btn.current { background: var(--caramel-dark); color: var(--offwhite); }
.page-btn .icon { width: 1em; height: 1em; }
.dots { padding: 0 0.3rem; font-weight: 600; }
</style>