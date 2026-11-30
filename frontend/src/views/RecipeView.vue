<script setup>
import { ref, computed, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api, ApiError } from '../api'
import { auth, isAdmin } from '../auth'
import { showNotice } from '../notice'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import NotFoundView from './NotFoundView.vue'

const route = useRoute()
const router = useRouter()

// measurement из бэкенда: 1 — граммы, 2 — штуки, 3 — миллилитры
const UNITS = { 1: 'г', 2: 'шт.', 3: 'мл' }

const recipe = ref(null)
const loading = ref(true)
const notFound = ref(false)
const error = ref('')

let requestId = 0

async function loadRecipe() {
  const current = ++requestId
  loading.value = true
  error.value = ''
  notFound.value = false
  recipe.value = null
  try {
    const data = await api(`/recipes/${encodeURIComponent(route.params.id)}`)
    if (current !== requestId) return
    recipe.value = data
  } catch (e) {
    if (current !== requestId) return
    if (e instanceof ApiError && (e.status === 404 || e.status === 422)) {
      notFound.value = true
    } else if (!(e instanceof ApiError && e.status === 401)) {
      error.value = 'Не удалось загрузить рецепт. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
    }
  } finally {
    if (current === requestId) loading.value = false
  }
}

// Загружаем при открытии и при переходе на другой рецепт
watch(
  () => route.params.id,
  (id) => {
    if (id) loadRecipe()
  },
  { immediate: true },
)

/* ---------- права ---------- */
const isAuthor = computed(
  () => !!auth.user && !!recipe.value?.author && auth.user.id === recipe.value.author.id,
)
const canEdit = computed(() => isAuthor.value)
const canDelete = computed(() => isAuthor.value || isAdmin.value)

/* ---------- удобные значения для показа ---------- */
const authorName = computed(() => {
  const a = recipe.value?.author
  if (!a) return 'Автор не указан'
  return [a.first_name, a.last_name].filter(Boolean).join(' ') || 'Автор не указан'
})

function formatQuantity(q) {
  return Number(q).toLocaleString('ru-RU')
}

/* ---------- удаление ---------- */
const confirmOpen = ref(false)
const deleting = ref(false)

async function doDelete() {
  deleting.value = true
  try {
    await api(`/recipes/${recipe.value.id}`, { method: 'DELETE' })
    confirmOpen.value = false
    showNotice('Рецепт удалён')
    router.push('/')
  } catch (e) {
    confirmOpen.value = false
    if (e instanceof ApiError && e.status === 403) {
      showNotice('Недостаточно прав для удаления этого рецепта')
    } else if (e instanceof ApiError && e.status === 404) {
      showNotice('Этот рецепт уже удалён')
      router.push('/')
    } else if (!(e instanceof ApiError && e.status === 401)) {
      showNotice('Не удалось удалить рецепт. Попробуйте ещё раз.')
    }
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <NotFoundView v-if="notFound" />

  <main v-else class="recipe-page">
    <p v-if="loading" class="state">Загружаем рецепт…</p>

    <div v-else-if="error" class="state state-error">
      <p>{{ error }}</p>
      <button class="btn btn-neutral" type="button" @click="loadRecipe">Повторить</button>
    </div>

    <template v-else-if="recipe">
      <!-- Верхняя строка: назад слева, кнопки справа -->
      <div class="toolbar">
        <RouterLink to="/" class="btn-link back">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6" /></svg>
          К рецептам
        </RouterLink>

        <div v-if="canEdit || canDelete" class="actions">
          <RouterLink v-if="canEdit" :to="`/recipes/${recipe.id}/edit`" class="btn btn-neutral">
            <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M4 20h4L19 9l-4-4L4 16v4z" /><path d="M13.5 6.5l4 4" />
            </svg>
            Редактировать
          </RouterLink>
          <button v-if="canDelete" class="btn btn-outline" type="button" @click="confirmOpen = true">
            <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M4 7h16M10 11v6M14 11v6" />
              <path d="M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3" />
            </svg>
            Удалить
          </button>
        </div>
      </div>

      <article class="recipe">
        <!-- Шапка рецепта -->
        <header class="recipe-head">
          <h1>{{ recipe.title }}</h1>
          <ul class="facts">
            <li v-if="recipe.cuisine" class="cuisine">{{ recipe.cuisine.name }}</li>
            <li class="fact">
              <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg>
              {{ recipe.cooking_time }} мин
            </li>
            <li class="fact" :aria-label="`Сложность ${recipe.difficulty} из 5`">
              <span>Сложность</span>
              <span class="dots">
                <span v-for="n in 5" :key="n" class="dot" :class="{ on: n <= recipe.difficulty }"></span>
              </span>
            </li>
            <li class="fact">
              <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4" /><path d="M4 20c0-4 3.5-6 8-6s8 2 8 6" /></svg>
              {{ authorName }}
            </li>
          </ul>
        </header>

        <div class="recipe-body">
          <!-- Левая колонка: ингредиенты и аллергены -->
          <aside class="side">
            <section class="panel">
              <h2>Ингредиенты</h2>
              <ul v-if="recipe.ingredients && recipe.ingredients.length" class="ingredients">
                <li v-for="ing in recipe.ingredients" :key="ing.id">
                  <span class="ing-name">{{ ing.name }}</span>
                  <span class="ing-qty">{{ formatQuantity(ing.quantity) }} {{ UNITS[ing.measurement] ?? '' }}</span>
                </li>
              </ul>
              <p v-else class="muted">Ингредиенты не указаны</p>
            </section>

            <section class="panel">
              <h2>Аллергены</h2>
              <ul v-if="recipe.allergens && recipe.allergens.length" class="allergens">
                <li v-for="al in recipe.allergens" :key="al.id">{{ al.name }}</li>
              </ul>
              <p v-else class="muted">Аллергены не указаны</p>
            </section>
          </aside>

          <!-- Правая колонка: способ приготовления -->
          <section class="panel steps">
            <h2>Приготовление</h2>
            <p v-if="recipe.description" class="description">{{ recipe.description }}</p>
            <p v-else class="muted">Описание не добавлено</p>
          </section>
        </div>
      </article>
    </template>

    <ConfirmDialog
      :open="confirmOpen"
      title="Удалить рецепт?"
      :text="recipe ? `Рецепт «${recipe.title}» будет удалён безвозвратно.` : ''"
      confirm-text="Да, удалить"
      cancel-text="Отмена"
      :loading="deleting"
      @confirm="doDelete"
      @cancel="confirmOpen = false"
    />
  </main>
</template>

<style scoped>
.recipe-page {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 1.5rem 2rem 2.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

/* Верхняя строка с кнопками */
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}
.back { display: inline-flex; align-items: center; gap: 0.3rem; }
.back .icon { width: 1.1rem; height: 1.1rem; }
.actions { display: flex; gap: 0.75rem; flex-wrap: wrap; margin-left: auto; }
/* Обе кнопки одной высоты: у контурной есть рамка, у залитой — прозрачная рамка */
.actions .btn { padding: 0.5rem 1.4rem; border: 2px solid transparent; }
.actions .btn-outline { border-color: var(--text); }

/* Блок рецепта */
.recipe {
  background: var(--beige);
  border-radius: var(--radius-block);
  padding: 2.25rem 2.5rem 2.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.75rem;
}
.recipe-head h1 { font-size: 2.3rem; overflow-wrap: anywhere; }

.facts {
  list-style: none;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.6rem 1.5rem;
  margin-top: 1rem;
}
.cuisine {
  padding: 0.15rem 0.95rem;
  border: 2px solid var(--caramel-dark);
  border-radius: var(--radius-btn);
  color: var(--caramel-dark);
  font-weight: 700;
}
.fact { display: flex; align-items: center; gap: 0.5rem; font-weight: 600; font-size: 1.05rem; }
.fact .icon { width: 1.3rem; height: 1.3rem; }
.dots { display: inline-flex; gap: 0.3rem; }
.dot {
  width: 0.8rem;
  height: 0.8rem;
  border-radius: 50%;
  border: 2px solid var(--caramel-dark);
}
.dot.on { background: var(--caramel-dark); }

/* Две колонки: слева ингредиенты, справа текст; при нехватке места колонки встают друг под друга */
.recipe-body { display: flex; flex-wrap: wrap; gap: 1.5rem; align-items: flex-start; }
.side { flex: 0 1 22rem; display: flex; flex-direction: column; gap: 1.5rem; min-width: 0; }
.steps { flex: 1 1 24rem; min-width: 0; }

.panel {
  background: var(--offwhite);
  border-radius: var(--radius-card);
  padding: 1.5rem 1.75rem 1.75rem;
}
.panel h2 { font-size: 1.5rem; margin-bottom: 1.1rem; }
/* Короткая цветная черта под заголовком раздела */
.panel h2::after {
  content: '';
  display: block;
  width: 3rem;
  height: 4px;
  margin-top: 0.5rem;
  border-radius: 4px;
  background: var(--caramel-dark);
}

.ingredients { list-style: none; }
.ingredients li {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 1rem;
  padding: 0.6rem 0;
  border-bottom: 1px dashed rgba(64, 31, 26, 0.3);
  font-size: 1.05rem;
}
.ingredients li:last-child { border-bottom: none; padding-bottom: 0; }
.ing-name { overflow-wrap: anywhere; }
.ing-qty { font-weight: 700; white-space: nowrap; }

.allergens { list-style: none; display: flex; flex-wrap: wrap; gap: 0.5rem; }
.allergens li {
  padding: 0.2rem 0.9rem;
  border: 2px solid var(--caramel-dark);
  border-radius: var(--radius-btn);
  color: var(--caramel-dark);
  font-weight: 600;
  font-size: 0.95rem;
}

/* Текст рецепта: крупнее, с большим межстрочным интервалом, переносы строк сохраняются */
.description {
  font-size: 1.1rem;
  line-height: 1.8;
  max-width: 46rem;
  white-space: pre-line;
  overflow-wrap: anywhere;
}
.muted { opacity: 0.7; }

/* Состояния загрузки и ошибки */
.state {
  background: var(--cream);
  border-radius: var(--radius-block);
  padding: 2rem;
  text-align: center;
  font-size: 1.05rem;
}
.state .btn { margin-top: 1rem; }
.state-error { color: var(--red-dark); font-weight: 600; }
</style>