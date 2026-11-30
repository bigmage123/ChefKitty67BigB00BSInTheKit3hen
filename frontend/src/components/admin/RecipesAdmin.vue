<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { api, ApiError } from '../../api'
import { showNotice } from '../../notice'
import AppPagination from '../AppPagination.vue'
import ConfirmDialog from '../ConfirmDialog.vue'
import './admin.css'

const PAGE_SIZE = 10
const norm = (s) => s.trim().toLowerCase().replaceAll('ё', 'е')

const recipes = ref([])
const loading = ref(true)
const loadError = ref('')
const message = ref('')

async function load(silent = false) {
  if (!silent) loading.value = true
  loadError.value = ''
  try {
    const data = await api('/recipes/', { params: { skip: 0, limit: 1000 } })
    recipes.value = Array.isArray(data) ? data : (data.items ?? [])
  } catch {
    loadError.value = 'Не удалось загрузить рецепты. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
  } finally {
    loading.value = false
  }
}
onMounted(() => load())

/* ---------- поиск и страницы ---------- */
const search = ref('')
const page = ref(1)

const sorted = computed(() =>
  [...recipes.value].sort((a, b) => a.title.localeCompare(b.title, 'ru')),
)
const filtered = computed(() => {
  const q = norm(search.value)
  if (!q) return sorted.value
  return sorted.value.filter((r) => norm(r.title).includes(q))
})
const pages = computed(() => Math.max(1, Math.ceil(filtered.value.length / PAGE_SIZE)))
const pageItems = computed(() =>
  filtered.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE),
)

watch(search, () => {
  page.value = 1
})
watch(pages, (p) => {
  if (page.value > p) page.value = p
})

function authorName(r) {
  const name = [r.author?.first_name, r.author?.last_name].filter(Boolean).join(' ')
  return name || '—'
}

/* ---------- удаление ---------- */
const deleteTarget = ref(null)
const deleting = ref(false)

function askDelete(recipe) {
  message.value = ''
  deleteTarget.value = recipe
}

async function confirmDelete() {
  const recipe = deleteTarget.value
  deleting.value = true
  try {
    await api(`/recipes/${recipe.id}`, { method: 'DELETE' })
    deleteTarget.value = null
    await load(true)
    showNotice('Рецепт удалён')
  } catch (e) {
    deleteTarget.value = null
    if (e instanceof ApiError && e.status === 404) {
      await load(true)
      message.value = 'Этот рецепт уже был удалён.'
    } else if (e instanceof ApiError && e.status === 403) {
      message.value =
        'Сервер не разрешил удалить этот рецепт. Администратору это должно быть разрешено: сообщите разработчикам бэкенда.'
    } else if (!(e instanceof ApiError && e.status === 401)) {
      message.value = 'Не удалось удалить рецепт. Попробуйте ещё раз.'
    }
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <section class="ad-zone" aria-label="Рецепты">
    <div class="ad-head">
      <h2>Рецепты</h2>
    </div>

    <div class="ad-toolbar">
      <label class="ad-search">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></svg>
        <input
          v-model="search"
          type="text"
          placeholder="Найти рецепт по названию"
          aria-label="Найти рецепт по названию"
          autocomplete="off"
        />
        <button v-if="search" class="ad-clear" type="button" aria-label="Очистить поиск" @click="search = ''">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
        </button>
      </label>
      <span v-if="!loading && !loadError" class="ad-count">Найдено: {{ filtered.length }}</span>
    </div>

    <p v-if="message" class="ad-msg" role="alert">{{ message }}</p>

    <div v-if="loadError" class="ad-state ad-state-error">
      <p>{{ loadError }}</p>
      <button class="btn btn-neutral" type="button" @click="load()">Повторить</button>
    </div>
    <p v-else-if="loading" class="ad-state">Загружаем…</p>

    <template v-else>
      <table v-if="pageItems.length" class="ad-table">
        <thead>
          <tr>
            <th class="col-id">ID</th>
            <th>Название</th>
            <th>Кухня</th>
            <th>Автор</th>
            <th class="col-actions"><span class="sr-only">Действия</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in pageItems" :key="r.id" class="ad-row">
            <td class="col-id">{{ r.id }}</td>
            <td class="ad-name">
              <RouterLink :to="`/recipes/${r.id}`" class="title-link">{{ r.title }}</RouterLink>
            </td>
            <td>{{ r.cuisine?.name || '—' }}</td>
            <td>{{ authorName(r) }}</td>
            <td class="col-actions">
              <div class="ad-actions">
                <RouterLink :to="`/recipes/${r.id}`" class="ad-icon-btn" title="Открыть рецепт" aria-label="Открыть рецепт">
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></svg>
                </RouterLink>
                <button class="ad-icon-btn" type="button" title="Удалить" aria-label="Удалить" @click="askDelete(r)">
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16" /><path d="M9 7V4h6v3" /><path d="M6 7l1 13h10l1-13" /><path d="M10 11v6M14 11v6" /></svg>
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

      <p v-else class="ad-state">
        {{ recipes.length === 0 ? 'Рецепты пока не добавлены.' : 'По вашему запросу ничего не найдено.' }}
      </p>

      <AppPagination :page="page" :pages="pages" @change="page = $event" />
    </template>

    <ConfirmDialog
      :open="!!deleteTarget"
      :title="deleteTarget ? `Удалить рецепт «${deleteTarget.title}»?` : ''"
      text="Рецепт будет удалён безвозвратно."
      confirm-text="Удалить"
      cancel-text="Отмена"
      :loading="deleting"
      @confirm="confirmDelete"
      @cancel="deleteTarget = null"
    />
  </section>
</template>

<style scoped>
.title-link:hover { text-decoration: underline; }
</style>