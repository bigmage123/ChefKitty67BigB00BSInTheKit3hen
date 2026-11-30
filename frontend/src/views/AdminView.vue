<script setup>
import { computed, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import DictionaryTable from '../components/admin/DictionaryTable.vue'
import RecipesAdmin from '../components/admin/RecipesAdmin.vue'
import UsersAdmin from '../components/admin/UsersAdmin.vue'

const SECTIONS = [
  {
    key: 'cuisines',
    title: 'Кухни',
    hint: 'Справочник кухонь',
    icon: 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z M3 12h18 M12 3c3 3 3 15 0 18 M12 3c-3 3-3 15 0 18',
  },
  {
    key: 'allergens',
    title: 'Аллергены',
    hint: 'Справочник аллергенов',
    icon: 'M12 4l9 16H3L12 4z M12 10v4 M12 17.2v.1',
  },
  {
    key: 'ingredients',
    title: 'Ингредиенты',
    hint: 'Справочник ингредиентов',
    icon: 'M5 19c0-9 5-14 14-14 0 9-5 14-14 14z M5 19l8-8',
  },
  {
    key: 'recipes',
    title: 'Рецепты',
    hint: 'Модерация рецептов',
    icon: 'M4 5h11a3 3 0 0 1 3 3v11H7a3 3 0 0 1-3-3V5z M8 9h6 M8 13h6',
  },
  {
    key: 'users',
    title: 'Пользователи',
    hint: 'Учётные записи',
    icon: 'M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z M2.5 20c0-3.5 3-5 6.5-5s6.5 1.5 6.5 5 M17 5a3 3 0 0 1 0 6 M18.5 15c2 0.6 3 2 3 5',
  },
]
const DICTIONARIES = ['cuisines', 'allergens', 'ingredients']

const route = useRoute()
const router = useRouter()

const current = computed(() => SECTIONS.find((s) => s.key === route.params.section) || null)

// Несуществующий раздел в адресе (например, /admin/abc) -> возвращаемся на /admin
watch(
  () => route.params.section,
  (section) => {
    if (section && !current.value) router.replace('/admin')
  },
  { immediate: true },
)
</script>

<template>
  <main class="admin-page">
    <h1>Администрирование</h1>

    <nav class="sections" aria-label="Разделы администрирования">
      <RouterLink
        v-for="s in SECTIONS"
        :key="s.key"
        :to="`/admin/${s.key}`"
        class="section-card"
        :class="{ active: current?.key === s.key }"
        :aria-current="current?.key === s.key ? 'page' : undefined"
      >
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="s.icon" /></svg>
        <span class="section-title">{{ s.title }}</span>
        <span class="section-hint">{{ s.hint }}</span>
      </RouterLink>
    </nav>

    <DictionaryTable v-if="current && DICTIONARIES.includes(current.key)" :key="current.key" :kind="current.key" />
    <RecipesAdmin v-else-if="current?.key === 'recipes'" />
    <UsersAdmin v-else-if="current?.key === 'users'" />
    <p v-else class="placeholder">Выберите раздел, с которым хотите работать.</p>
  </main>
</template>

<style scoped>
.admin-page {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 1.5rem 2rem 2.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}
.admin-page h1 { font-size: 2.3rem; }

.sections { display: flex; flex-wrap: wrap; gap: 1rem; }
.section-card {
  flex: 1 1 11rem;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.3rem;
  padding: 1.25rem 1.4rem;
  background: var(--green-light);
  color: var(--text);
  border: 3px solid transparent;
  border-radius: var(--radius-card);
  transition: filter 0.15s ease, background 0.15s ease, border-color 0.15s ease;
}
.section-card:hover { filter: brightness(1.04); }
.section-card.active { background: var(--khaki); color: var(--offwhite); }
.section-card .icon { width: 1.8rem; height: 1.8rem; margin-bottom: 0.3rem; }
.section-title { font-family: var(--font-head); font-size: 1.3rem; font-weight: 700; }
.section-hint { font-size: 0.9rem; opacity: 0.75; }

.placeholder {
  background: var(--cream);
  border-radius: var(--radius-block);
  padding: 2rem;
  text-align: center;
  font-size: 1.1rem;
}
</style>