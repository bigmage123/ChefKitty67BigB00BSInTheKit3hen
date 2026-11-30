<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { RouterLink } from 'vue-router'
import { api } from '../api'
import { isAuthenticated } from '../auth'
import RecipeCard from '../components/RecipeCard.vue'
import AppPagination from '../components/AppPagination.vue'

const PAGE_SIZE = 8

/* Приведение к единому виду для сравнения: без учёта регистра и ё = е */
const norm = (s) => s.toLowerCase().replaceAll('ё', 'е')

/* ---------- фильтры ---------- */
const searchInput = ref('')
const appliedSearch = ref('')
const sortField = ref('title')
const sortDir = ref('asc')
const selected = ref([]) // выбранные ингредиенты: [{ id, name }]

/* ---------- список рецептов ---------- */
const recipes = ref([])
const total = ref(0)
const page = ref(1)
const pages = ref(1)
const loading = ref(false)
const error = ref('')
const listTop = ref(null)

let requestId = 0

async function loadRecipes() {
  const current = ++requestId
  loading.value = true
  error.value = ''
  try {
    const data = await api('/recipes/paginated/', {
      params: {
        name__like: appliedSearch.value,
        ingredient_id: selected.value.map((i) => i.id),
        sort: (sortDir.value === 'desc' ? '-' : '') + sortField.value,
        page: page.value,
        size: PAGE_SIZE,
      },
    })
    if (current !== requestId) return
    recipes.value = data.items
    total.value = data.total
    pages.value = Math.max(data.pages || 1, 1)
  } catch {
    if (current !== requestId) return
    error.value = 'Не удалось загрузить рецепты. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
    recipes.value = []
    total.value = 0
    pages.value = 1
  } finally {
    if (current === requestId) loading.value = false
  }
}

function applyFilters() {
  page.value = 1
  loadRecipes()
}

function goToPage(p) {
  page.value = p
  loadRecipes()
  listTop.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function onSearch() {
  titleListOpen.value = false
  appliedSearch.value = searchInput.value.trim()
  applyFilters()
}

watch([sortField, sortDir], applyFilters)

const hasFilters = computed(() => !!appliedSearch.value || selected.value.length > 0)

function resetAll() {
  searchInput.value = ''
  appliedSearch.value = ''
  sortField.value = 'title'
  sortDir.value = 'asc'
  selected.value = []
  ingQuery.value = ''
  listOpen.value = false
  titleListOpen.value = false
  applyFilters()
}

/* ---------- подсказки в поиске по названию ---------- */
const allTitles = ref([])
const titleListOpen = ref(false)

const titleSuggestions = computed(() => {
  const q = norm(searchInput.value.trim())
  if (!q) return []
  return allTitles.value
    .filter((t) => norm(t).includes(q))
    .sort((a, b) => Number(!norm(a).startsWith(q)) - Number(!norm(b).startsWith(q)))
    .slice(0, 6)
})

const showTitleList = computed(() => titleListOpen.value && titleSuggestions.value.length > 0)

function pickTitle(title) {
  searchInput.value = title
  onSearch()
}

/* ---------- фильтр по ингредиентам ---------- */
const allIngredients = ref([])
const ingQuery = ref('')
const listOpen = ref(false)

const suggestions = computed(() => {
  const q = norm(ingQuery.value.trim())
  if (!q) return []
  return allIngredients.value
    .filter((i) => !selected.value.some((s) => s.id === i.id) && norm(i.name).includes(q))
    .slice(0, 6)
})

const showList = computed(() => listOpen.value && ingQuery.value.trim() !== '')

function addIngredient(ing) {
  selected.value.push(ing)
  ingQuery.value = ''
  listOpen.value = false
  applyFilters()
}

function removeIngredient(id) {
  selected.value = selected.value.filter((i) => i.id !== id)
  applyFilters()
}

function onIngEnter() {
  if (suggestions.value[0]) addIngredient(suggestions.value[0])
}

/* ---------- закрытие списков подсказок по клику в стороне ---------- */
function onDocumentClick(e) {
  if (!e.target.closest('.ing-search')) listOpen.value = false
  if (!e.target.closest('.title-search')) titleListOpen.value = false
}

onMounted(async () => {
  document.addEventListener('click', onDocumentClick)
  loadRecipes()
  try {
    allIngredients.value = await api('/ingredients/', { params: { skip: 0, limit: 1000 } })
  } catch {
    /* список подсказок просто останется пустым */
  }
  try {
    const all = await api('/recipes/', { params: { skip: 0, limit: 1000 } })
    allTitles.value = [...new Set(all.map((r) => r.title))]
  } catch {
    /* подсказки по названиям не появятся, поиск при этом работает */
  }
})

onUnmounted(() => document.removeEventListener('click', onDocumentClick))
</script>

<template>
  <main class="content">
    <section class="welcome">
      <h1>Добро пожаловать в «рецептуар» котёнка Мурзика!</h1>
      <p>Мурзик живёт у бабушки в деревне и очень любит готовить, но он ещё совсем новичок, поэтому ему нужна Ваша помощь!</p>
      <p>Хотите поделиться с Мурзиком и остальными своим рецептом?</p>
      <RouterLink to="/recipes/new" class="btn btn-accent">Создать рецепт</RouterLink>
    </section>

    <section class="filters" aria-label="Поиск и фильтры">
      <div class="filters-row">
        <div class="title-search">
          <form class="field field-search" @submit.prevent="onSearch">
            <input
              v-model="searchInput"
              type="text"
              placeholder="Найти рецепт по названию"
              aria-label="Название рецепта"
              autocomplete="off"
              @input="titleListOpen = true"
              @focus="titleListOpen = true"
              @keydown.esc="titleListOpen = false"
            />
            <button class="search-btn" type="submit" aria-label="Найти">
              <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></svg>
            </button>
          </form>
          <ul v-if="showTitleList" class="ing-list">
            <li v-for="title in titleSuggestions" :key="title">
              <button type="button" @click="pickTitle(title)">{{ title }}</button>
            </li>
          </ul>
        </div>

        <label class="field field-select">
          <span class="field-label">Сортировать по</span>
          <select v-model="sortField">
            <option value="title">названию</option>
            <option value="cooking_time">времени приготовления</option>
            <option value="difficulty">сложности</option>
          </select>
        </label>

        <label class="field field-select">
          <select v-model="sortDir" aria-label="Порядок сортировки">
            <option value="asc">по возрастанию</option>
            <option value="desc">по убыванию</option>
          </select>
        </label>
      </div>

      <div>
        <div class="filter-group-title">Что есть в холодильнике</div>
        <div class="ingredient-filter">
          <div class="ing-search">
            <label class="field">
              <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></svg>
              <input
                v-model="ingQuery"
                type="text"
                placeholder="Добавить ингредиент"
                autocomplete="off"
                @input="listOpen = true"
                @focus="listOpen = true"
                @keydown.enter.prevent="onIngEnter"
                @keydown.esc="listOpen = false"
              />
            </label>
            <ul v-if="showList" class="ing-list">
              <li v-for="ing in suggestions" :key="ing.id">
                <button type="button" @click="addIngredient(ing)">{{ ing.name }}</button>
              </li>
              <li v-if="suggestions.length === 0" class="ing-empty">Такого ингредиента нет в справочнике</li>
            </ul>
          </div>

          <div class="chips">
            <span v-for="ing in selected" :key="ing.id" class="chip">
              {{ ing.name }}
              <button type="button" :aria-label="`Убрать ингредиент ${ing.name}`" @click="removeIngredient(ing.id)">
                <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
              </button>
            </span>
            <span v-if="selected.length === 0" class="chips-hint">Ингредиенты пока не выбраны</span>
          </div>
        </div>
      </div>

      <div class="filters-row">
        <button class="btn btn-neutral" type="button" @click="resetAll">Сбросить</button>
      </div>
    </section>

    <div ref="listTop" class="section-head">
      <h2>Все рецепты</h2>
      <span v-if="!error" class="count">Найдено: {{ total }}</span>
    </div>

    <p v-if="error" class="state state-error">{{ error }}</p>
    <p v-else-if="loading && recipes.length === 0" class="state">Загружаем рецепты…</p>
    <div v-else-if="recipes.length === 0" class="state">
      <p v-if="hasFilters">По вашему запросу ничего не найдено. Попробуйте изменить поиск или нажмите «Сбросить».</p>
      <template v-else>
        <p>Рецепты пока не добавлены.</p>
        <p v-if="isAuthenticated"><RouterLink to="/recipes/new" class="state-link">Создать первый рецепт</RouterLink></p>
      </template>
    </div>

    <section v-else class="recipes" aria-label="Список рецептов">
      <RecipeCard v-for="recipe in recipes" :key="recipe.id" :recipe="recipe" />
    </section>

    <AppPagination :page="page" :pages="pages" @change="goToPage" />
  </main>
</template>

<style scoped>
.content {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 1.5rem 2rem 2rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

/* Приветственная карточка */
.welcome {
  background: var(--form-bg);
  border-radius: var(--radius-block);
  padding: 2.25rem 2.75rem;
  color: var(--offwhite);
}
.welcome h1 { font-size: 2.3rem; margin-bottom: 1.1rem; }
.welcome p { max-width: 48rem; margin-bottom: 0.75rem; font-size: 1.1rem; }
.welcome .btn { margin-top: 0.75rem; }

/* Поиск и фильтры */
.filters {
  background: var(--cream);
  border-radius: var(--radius-block);
  padding: 1.75rem 2rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}
.filters-row { display: flex; gap: 0.75rem; flex-wrap: wrap; align-items: center; }

.field {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  background: var(--offwhite);
  border: 2px solid var(--green-light);
  border-radius: var(--radius-btn);
  padding: 0 1.1rem;
  color: var(--text);
}
.field:focus-within { border-color: var(--caramel-dark); }
.field input,
.field select {
  border: none;
  outline: none;
  background: transparent;
  font-size: 1rem;
  color: var(--text);
  padding: 0.6rem 0;
  width: 100%;
}

.title-search { position: relative; flex: 1 1 20rem; }
.field-search { padding: 0.2rem 0.3rem 0.2rem 1.4rem; }
.field-search input { font-size: 1.1rem; }
.search-btn {
  width: 2.6rem;
  height: 2.6rem;
  flex-shrink: 0;
  border: none;
  border-radius: 50%;
  background: var(--caramel-dark);
  color: var(--offwhite);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: filter 0.15s ease;
}
.search-btn:hover { filter: brightness(1.12); }
.search-btn .icon { width: 1.3rem; height: 1.3rem; }

.field-select { flex: 0 1 auto; }
.field-select select {
  appearance: none;
  -webkit-appearance: none;
  padding-right: 1.5rem;
  cursor: pointer;
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8' fill='none' stroke='%23401f1a' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M1 1.5l5 5 5-5'/%3E%3C/svg%3E") no-repeat right center;
}
.field-label { font-size: 0.9rem; font-weight: 600; white-space: nowrap; }

/* Ингредиенты */
.filter-group-title { font-family: var(--font-head); font-size: 1.2rem; font-weight: 700; margin-bottom: 0.75rem; }
.ingredient-filter { display: flex; flex-wrap: wrap; align-items: center; gap: 0.6rem 1rem; }
.ing-search { position: relative; flex: 0 1 18rem; }
.ing-search .field { padding: 0 0.9rem; }
.ing-search .field input { font-size: 0.95rem; padding: 0.4rem 0; }
.ing-search .icon { width: 1em; height: 1em; }

/* Выпадающий список подсказок (общий для обоих полей) */
.ing-list {
  position: absolute;
  top: calc(100% + 0.4rem);
  left: 0;
  right: 0;
  z-index: 5;
  list-style: none;
  background: var(--offwhite);
  border: 2px solid var(--green-light);
  border-radius: var(--radius-card);
  box-shadow: 0 0.5rem 1rem rgba(64, 31, 26, 0.18);
  padding: 0.35rem;
  max-height: 14rem;
  overflow-y: auto;
}
.ing-list button {
  display: block;
  width: 100%;
  text-align: left;
  background: none;
  border: none;
  cursor: pointer;
  padding: 0.45rem 0.8rem;
  border-radius: 12px;
  font-size: 0.95rem;
  color: var(--text);
}
.ing-list button:hover,
.ing-list button:focus-visible { background: var(--cream); }
.ing-empty { padding: 0.5rem 0.8rem; font-size: 0.9rem; opacity: 0.75; }

.chips { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.chip {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.25rem 0.5rem 0.25rem 1rem;
  background: var(--green-dark);
  color: var(--offwhite);
  border-radius: var(--radius-btn);
  font-size: 0.95rem;
  font-weight: 500;
}
.chip button {
  width: 1.5rem;
  height: 1.5rem;
  border: none;
  border-radius: 50%;
  background: none;
  color: inherit;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.chip button:hover { background: rgba(252, 251, 247, 0.2); }
.chip .icon { width: 0.85rem; height: 0.85rem; stroke-width: 2.2; }
.chips-hint { font-size: 0.9rem; opacity: 0.7; }

/* Список */
.section-head { display: flex; align-items: baseline; justify-content: space-between; gap: 1rem; scroll-margin-top: 1rem; }
.section-head h2 { font-size: 2rem; }
.section-head .count { font-weight: 500; opacity: 0.75; }

.recipes {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(16rem, 1fr));
  gap: 1.25rem;
}

.state {
  background: var(--cream);
  border-radius: var(--radius-block);
  padding: 2rem;
  text-align: center;
  font-size: 1.05rem;
}
.state p + p { margin-top: 0.5rem; }
.state-error { color: var(--red-dark); font-weight: 600; }
.state-link { color: var(--accent); font-weight: 600; text-decoration: underline; }
</style>