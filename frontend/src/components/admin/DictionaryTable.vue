<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { api, ApiError } from '../../api'
import { showNotice } from '../../notice'
import AppPagination from '../AppPagination.vue'
import ConfirmDialog from '../ConfirmDialog.vue'
import './admin.css'

const props = defineProps({ kind: { type: String, required: true } })

const PAGE_SIZE = 10
const norm = (s) => s.trim().toLowerCase().replaceAll('ё', 'е')

// Автофокус на поле, которое только что появилось
const vFocus = { mounted: (el) => el.focus() }

async function loadAllRecipes() {
  return api('/recipes/', { params: { skip: 0, limit: 1000 } })
}

/* Тексты и особенности каждого справочника */
const CONFIGS = {
  cuisines: {
    endpoint: 'cuisines',
    title: 'Кухни',
    addText: 'Добавить кухню',
    namePlaceholder: 'Название кухни',
    searchPlaceholder: 'Найти кухню по названию',
    emptyText: 'В справочнике пока нет ни одной кухни.',
    duplicate: 'Кухня с таким наименованием уже существует',
    added: 'Кухня добавлена',
    deleted: 'Кухня удалена',
    inUse: (name) => `Кухня «${name}» используется в рецептах и не может быть удалена`,
    deleteTitle: (name) => `Удалить кухню «${name}»?`,
    isUsed: async (item) => (await loadAllRecipes()).some((r) => r.cuisine?.id === item.id),
  },
  allergens: {
    endpoint: 'allergens',
    title: 'Аллергены',
    addText: 'Добавить аллерген',
    namePlaceholder: 'Название аллергена',
    searchPlaceholder: 'Найти аллерген по названию',
    emptyText: 'В справочнике пока нет ни одного аллергена.',
    duplicate: 'Аллерген с таким наименованием уже существует',
    added: 'Аллерген добавлен',
    deleted: 'Аллерген удалён',
    inUse: (name) => `Аллерген «${name}» используется в рецептах и не может быть удалён`,
    deleteTitle: (name) => `Удалить аллерген «${name}»?`,
    isUsed: async (item) =>
      (await loadAllRecipes()).some((r) => (r.allergens || []).some((a) => a.id === item.id)),
  },
  ingredients: {
    endpoint: 'ingredients',
    title: 'Ингредиенты',
    addText: 'Добавить ингредиент',
    namePlaceholder: 'Название ингредиента',
    searchPlaceholder: 'Найти ингредиент по названию',
    emptyText: 'В справочнике пока нет ни одного ингредиента.',
    duplicate: 'Ингредиент с таким наименованием уже существует',
    added: 'Ингредиент добавлен',
    deleted: 'Ингредиент удалён',
    inUse: (name) => `Ингредиент «${name}» используется в рецептах и не может быть удалён`,
    deleteTitle: (name) => `Удалить ингредиент «${name}»?`,
    isUsed: async (item) => {
      const list = await api(`/ingredients/${item.id}/recipes`)
      return Array.isArray(list) && list.length > 0
    },
  },
}
const cfg = CONFIGS[props.kind]

/* ---------- данные ---------- */
const items = ref([])
const loading = ref(true)
const loadError = ref('')
const message = ref('') // сообщение об ошибке над таблицей
const highlightId = ref(null)

async function load(silent = false) {
  if (!silent) loading.value = true
  loadError.value = ''
  try {
    const data = await api(`/${cfg.endpoint}/`, { params: { skip: 0, limit: 1000 } })
    items.value = Array.isArray(data) ? data : (data.items ?? [])
  } catch {
    loadError.value = 'Не удалось загрузить данные. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
  } finally {
    loading.value = false
  }
}
onMounted(() => load())

/* ---------- поиск и страницы ---------- */
const search = ref('')
const page = ref(1)

const sorted = computed(() =>
  [...items.value].sort((a, b) => a.name.localeCompare(b.name, 'ru')),
)
const filtered = computed(() => {
  const q = norm(search.value)
  if (!q) return sorted.value
  return sorted.value.filter((i) => norm(i.name).includes(q))
})
const pages = computed(() => Math.max(1, Math.ceil(filtered.value.length / PAGE_SIZE)))
const pageItems = computed(() =>
  filtered.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE),
)

watch(search, () => {
  page.value = 1
  highlightId.value = null
})
watch(pages, (p) => {
  if (page.value > p) page.value = p
})

// Переходит на страницу, где лежит запись, и подсвечивает её
function focusItem(id) {
  if (!id) return
  const idx = sorted.value.findIndex((i) => i.id === id)
  if (idx === -1) return
  highlightId.value = id
  page.value = Math.floor(idx / PAGE_SIZE) + 1
}

/* ---------- проверки ---------- */
function validateName(raw, exceptId = null) {
  const name = raw.trim()
  if (!name) return 'Введите наименование'
  const duplicate = items.value.some((i) => i.id !== exceptId && norm(i.name) === norm(name))
  if (duplicate) return cfg.duplicate
  return ''
}

function serverError(e) {
  if (!(e instanceof ApiError)) return 'Не удалось связаться с сервером. Попробуйте ещё раз.'
  if (e.status === 401) return '' // сообщение о конце сеанса покажет main.js
  if (e.status === 403) return 'Недостаточно прав доступа'
  if (e.status === 409) return cfg.duplicate
  return 'Не удалось сохранить изменения. Попробуйте ещё раз.'
}

/* ---------- добавление ---------- */
const adding = ref(false)
const addName = ref('')
const addError = ref('')
const saving = ref(false)

function startAdd() {
  cancelEdit()
  message.value = ''
  highlightId.value = null
  adding.value = true
  addName.value = ''
  addError.value = ''
}
function cancelAdd() {
  adding.value = false
  addError.value = ''
}

async function saveAdd() {
  addError.value = validateName(addName.value)
  if (addError.value) return
  saving.value = true
  try {
    const created = await api(`/${cfg.endpoint}/`, {
      method: 'POST',
      body: { name: addName.value.trim() },
    })
    adding.value = false
    search.value = ''
    await load(true)
    showNotice(cfg.added)
    focusItem(created?.id)
  } catch (e) {
    addError.value = serverError(e)
  } finally {
    saving.value = false
  }
}

/* ---------- редактирование ---------- */
const editId = ref(null)
const editName = ref('')
const editError = ref('')

function startEdit(item) {
  cancelAdd()
  message.value = ''
  highlightId.value = null
  editId.value = item.id
  editName.value = item.name
  editError.value = ''
}
function cancelEdit() {
  editId.value = null
  editError.value = ''
}

async function saveEdit(item) {
  editError.value = validateName(editName.value, item.id)
  if (editError.value) return
  const name = editName.value.trim()
  if (name === item.name) {
    cancelEdit()
    return
  }
  saving.value = true
  try {
    await api(`/${cfg.endpoint}/${item.id}`, { method: 'PUT', body: { name } })
    cancelEdit()
    await load(true)
    showNotice('Изменения сохранены')
    focusItem(item.id)
  } catch (e) {
    editError.value = serverError(e)
  } finally {
    saving.value = false
  }
}

/* ---------- удаление ---------- */
const checkingId = ref(null) // запись, для которой проверяем «используется ли»
const deleteTarget = ref(null)
const deleting = ref(false)

async function askDelete(item) {
  message.value = ''
  highlightId.value = null
  checkingId.value = item.id
  try {
    if (await cfg.isUsed(item)) {
      message.value = cfg.inUse(item.name)
      return
    }
    deleteTarget.value = item
  } catch {
    message.value = 'Не удалось проверить, используется ли запись. Попробуйте ещё раз.'
  } finally {
    checkingId.value = null
  }
}

async function confirmDelete() {
  const item = deleteTarget.value
  deleting.value = true
  try {
    await api(`/${cfg.endpoint}/${item.id}`, { method: 'DELETE' })
    deleteTarget.value = null
    await load(true)
    showNotice(cfg.deleted)
  } catch (e) {
    deleteTarget.value = null
    if (e instanceof ApiError && e.status === 404) {
      await load(true)
      message.value = 'Эта запись уже была удалена.'
    } else if (e instanceof ApiError && e.status === 409) {
      message.value = cfg.inUse(item.name)
    } else if (e instanceof ApiError && e.status === 403) {
      message.value = 'Недостаточно прав доступа'
    } else if (!(e instanceof ApiError && e.status === 401)) {
      message.value = 'Не удалось удалить запись. Попробуйте ещё раз.'
    }
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <section class="ad-zone" :aria-label="cfg.title">
    <div class="ad-head">
      <h2>{{ cfg.title }}</h2>
      <button class="btn btn-confirm" type="button" @click="startAdd">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>
        {{ cfg.addText }}
      </button>
    </div>

    <div class="ad-toolbar">
      <label class="ad-search">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></svg>
        <input
          v-model="search"
          type="text"
          :placeholder="cfg.searchPlaceholder"
          :aria-label="cfg.searchPlaceholder"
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
      <table v-if="pageItems.length || adding" class="ad-table">
        <thead>
          <tr>
            <th class="col-id">ID</th>
            <th>Название</th>
            <th class="col-actions"><span class="sr-only">Действия</span></th>
          </tr>
        </thead>
        <tbody>
          <!-- Строка добавления -->
          <tr v-if="adding" class="ad-row ad-row-edit">
            <td class="col-id">—</td>
            <td>
              <input
                v-focus
                v-model="addName"
                class="ad-input"
                :class="{ invalid: addError }"
                type="text"
                :placeholder="cfg.namePlaceholder"
                aria-label="Наименование"
                autocomplete="off"
                @keydown.enter.prevent="saveAdd"
                @keydown.esc="cancelAdd"
              />
              <p v-if="addError" class="ad-error">{{ addError }}</p>
            </td>
            <td class="col-actions">
              <div class="ad-actions">
                <button class="btn btn-cancel ad-btn-sm" type="button" :disabled="saving" @click="cancelAdd">Отмена</button>
                <button class="btn btn-confirm ad-btn-sm" type="button" :disabled="saving" @click="saveAdd">Сохранить</button>
              </div>
            </td>
          </tr>

          <!-- Записи -->
          <tr
            v-for="item in pageItems"
            :key="item.id"
            class="ad-row"
            :class="{ 'ad-row-edit': editId === item.id, highlight: item.id === highlightId }"
          >
            <td class="col-id">{{ item.id }}</td>

            <td v-if="editId === item.id">
              <input
                v-focus
                v-model="editName"
                class="ad-input"
                :class="{ invalid: editError }"
                type="text"
                aria-label="Новое наименование"
                autocomplete="off"
                @keydown.enter.prevent="saveEdit(item)"
                @keydown.esc="cancelEdit"
              />
              <p v-if="editError" class="ad-error">{{ editError }}</p>
            </td>
            <td v-else class="ad-name">{{ item.name }}</td>

            <td class="col-actions">
              <div v-if="editId === item.id" class="ad-actions">
                <button class="btn btn-cancel ad-btn-sm" type="button" :disabled="saving" @click="cancelEdit">Отмена</button>
                <button class="btn btn-confirm ad-btn-sm" type="button" :disabled="saving" @click="saveEdit(item)">Сохранить</button>
              </div>
              <div v-else class="ad-actions">
                <button class="ad-icon-btn" type="button" title="Редактировать" aria-label="Редактировать" @click="startEdit(item)">
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20l4-1 11-11-3-3L5 16l-1 4z" /><path d="M14 6l3 3" /></svg>
                </button>
                <button
                  class="ad-icon-btn"
                  type="button"
                  title="Удалить"
                  aria-label="Удалить"
                  :disabled="checkingId === item.id"
                  @click="askDelete(item)"
                >
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16" /><path d="M9 7V4h6v3" /><path d="M6 7l1 13h10l1-13" /><path d="M10 11v6M14 11v6" /></svg>
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

      <p v-if="!pageItems.length && !adding" class="ad-state">
        {{ items.length === 0 ? cfg.emptyText : 'По вашему запросу ничего не найдено.' }}
      </p>

      <AppPagination :page="page" :pages="pages" @change="page = $event" />
    </template>

    <ConfirmDialog
      :open="!!deleteTarget"
      :title="deleteTarget ? cfg.deleteTitle(deleteTarget.name) : ''"
      text="Это действие нельзя отменить."
      confirm-text="Удалить"
      cancel-text="Отмена"
      :loading="deleting"
      @confirm="confirmDelete"
      @cancel="deleteTarget = null"
    />
  </section>
</template>