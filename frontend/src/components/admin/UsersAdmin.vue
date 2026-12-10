<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { api, ApiError } from '../../api'
import { auth, loadUser } from '../../auth'
import { showNotice } from '../../notice'
import AppPagination from '../AppPagination.vue'
import ConfirmDialog from '../ConfirmDialog.vue'
import './admin.css'

const PAGE_SIZE = 10
const COLS = 7
const norm = (s) => s.trim().toLowerCase().replaceAll('ё', 'е')

const users = ref([])
const loading = ref(true)
const loadState = ref('ok') // 'ok' | 'unavailable' | 'error'
const message = ref('')

const isMe = (u) => u.id === auth.user?.id

async function load(silent = false) {
  if (!silent) loading.value = true
  loadState.value = 'ok'
  try {
    const data = await api('/users/', { params: { skip: 0, limit: 1000 } })
    users.value = Array.isArray(data) ? data : (data.items ?? [])
  } catch (e) {
    // Нет такого адреса на сервере: эндпоинт списка ещё не добавлен
    const missing = e instanceof ApiError && [404, 405, 422].includes(e.status)
    loadState.value = missing ? 'unavailable' : 'error'
  } finally {
    loading.value = false
  }
}
onMounted(() => load())

/* ---------- поиск и страницы ---------- */
const search = ref('')
const page = ref(1)

const sorted = computed(() => [...users.value].sort((a, b) => a.email.localeCompare(b.email, 'ru')))
const filtered = computed(() => {
  const q = norm(search.value)
  if (!q) return sorted.value
  return sorted.value.filter((u) =>
    norm(`${u.email} ${u.first_name || ''} ${u.last_name || ''}`).includes(q),
  )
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

function fullName(u) {
  return [u.first_name, u.last_name].filter(Boolean).join(' ') || '—'
}

/* ---------- редактирование ---------- */
const editId = ref(null)
const form = reactive({ email: '', password: '', is_active: true, is_superuser: false, is_verified: false })
const errors = reactive({ email: '', password: '', general: '' })
const saving = ref(false)

function clearErrors() {
  errors.email = ''
  errors.password = ''
  errors.general = ''
}

function startEdit(u) {
  message.value = ''
  clearErrors()
  editId.value = u.id
  form.email = u.email
  form.password = ''
  form.is_active = !!u.is_active
  form.is_superuser = !!u.is_superuser
  form.is_verified = !!u.is_verified
}
function cancelEdit() {
  editId.value = null
  clearErrors()
}

async function saveEdit(u) {
  clearErrors()
  const email = form.email.trim()
  if (!email) {
    errors.email = 'Введите электронную почту'
    return
  }
  if (!/^\S+@\S+\.\S+$/.test(email)) {
    errors.email = 'Проверьте адрес электронной почты'
    return
  }

  // Отправляем только то, что изменилось
  const body = {}
  if (email !== u.email) body.email = email
  if (form.is_active !== !!u.is_active) body.is_active = form.is_active
  if (form.is_superuser !== !!u.is_superuser) body.is_superuser = form.is_superuser
  if (form.is_verified !== !!u.is_verified) body.is_verified = form.is_verified
  if (form.password) body.password = form.password

  if (Object.keys(body).length === 0) {
    cancelEdit()
    return
  }

  saving.value = true
  try {
    await api(`/users/${u.id}`, { method: 'PATCH', body })
    cancelEdit()
    await load(true)
    if (isMe(u)) await loadUser()
    showNotice('Изменения сохранены')
  } catch (e) {
    if (!(e instanceof ApiError)) {
      errors.general = 'Не удалось связаться с сервером. Попробуйте ещё раз.'
    } else if (e.status === 400 && e.detail === 'UPDATE_USER_EMAIL_ALREADY_EXISTS') {
      errors.email = 'Пользователь с такой почтой уже существует'
    } else if (e.status === 400 && e.detail && typeof e.detail === 'object' && e.detail.reason) {
      errors.password = e.detail.reason
    } else if (e.status === 403) {
      errors.general = 'Недостаточно прав доступа'
    } else if (e.status === 404) {
      cancelEdit()
      await load(true)
      message.value = 'Этот пользователь уже был удалён.'
    } else if (e.status !== 401) {
      errors.general = 'Не удалось сохранить изменения. Проверьте данные и попробуйте ещё раз.'
    }
  } finally {
    saving.value = false
  }
}

/* ---------- удаление ---------- */
const deleteTarget = ref(null)
const deleting = ref(false)

function askDelete(u) {
  message.value = ''
  deleteTarget.value = u
}

async function confirmDelete() {
  const u = deleteTarget.value
  deleting.value = true
  try {
    await api(`/users/${u.id}`, { method: 'DELETE' })
    deleteTarget.value = null
    await load(true)
    showNotice('Учётная запись удалена')
  } catch (e) {
    deleteTarget.value = null
    if (e instanceof ApiError && e.status === 404) {
      await load(true)
      message.value = 'Этот пользователь уже был удалён.'
    } else if (e instanceof ApiError && e.status === 403) {
      message.value = 'Недостаточно прав доступа'
    } else if (!(e instanceof ApiError && e.status === 401)) {
      message.value = 'Не удалось удалить учётную запись. Попробуйте ещё раз.'
    }
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <section class="ad-zone" aria-label="Пользователи">
    <div class="ad-head">
      <h2>Пользователи</h2>
    </div>

    <div class="ad-toolbar">
      <label class="ad-search">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></svg>
        <input
          v-model="search"
          type="text"
          placeholder="Найти по почте или имени"
          aria-label="Найти пользователя по почте или имени"
          autocomplete="off"
        />
        <button v-if="search" class="ad-clear" type="button" aria-label="Очистить поиск" @click="search = ''">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
        </button>
      </label>
      <span v-if="!loading && loadState === 'ok'" class="ad-count">Найдено: {{ filtered.length }}</span>
    </div>

    <p v-if="message" class="ad-msg" role="alert">{{ message }}</p>

    <p v-if="loading" class="ad-state">Загружаем…</p>

    <div v-else-if="loadState === 'unavailable'" class="ad-state ad-state-error">
      <p>
        Список пользователей пока недоступен: на сервере нет адреса GET /api/users/.
        Как только разработчики бэкенда его добавят, этот раздел заработает.
      </p>
      <button class="btn btn-neutral" type="button" @click="load()">Проверить снова</button>
    </div>

    <div v-else-if="loadState === 'error'" class="ad-state ad-state-error">
      <p>Не удалось загрузить пользователей. Проверьте, что бэкенд запущен, и попробуйте ещё раз.</p>
      <button class="btn btn-neutral" type="button" @click="load()">Повторить</button>
    </div>

    <template v-else>
      <table v-if="pageItems.length" class="ad-table">
        <thead>
          <tr>
            <th class="col-id">ID</th>
            <th>Почта</th>
            <th>Имя</th>
            <th>Роль</th>
            <th>Статус</th>
            <th>Почта</th>
            <th class="col-actions"><span class="sr-only">Действия</span></th>
          </tr>
        </thead>
        <tbody>
          <template v-for="u in pageItems" :key="u.id">
            <!-- Режим редактирования -->
            <tr v-if="editId === u.id" class="ad-row ad-row-edit">
              <td :colspan="COLS">
                <form class="u-form" novalidate @submit.prevent="saveEdit(u)">
                  <h3>Редактирование пользователя</h3>

                  <div class="u-grid">
                    <div class="u-field">
                      <label :for="`email-${u.id}`">Электронная почта</label>
                      <input
                        :id="`email-${u.id}`"
                        v-model="form.email"
                        class="ad-input"
                        :class="{ invalid: errors.email }"
                        type="email"
                        autocomplete="off"
                      />
                      <p v-if="errors.email" class="ad-error">{{ errors.email }}</p>
                    </div>

                    <div class="u-field">
                      <label :for="`pass-${u.id}`">Новый пароль</label>
                      <input
                        :id="`pass-${u.id}`"
                        v-model="form.password"
                        class="ad-input"
                        :class="{ invalid: errors.password }"
                        type="password"
                        autocomplete="new-password"
                        placeholder="Оставьте пустым, чтобы не менять"
                      />
                      <p v-if="errors.password" class="ad-error">{{ errors.password }}</p>
                    </div>
                  </div>

                  <div class="u-checks">
                    <label class="check">
                      <input v-model="form.is_active" type="checkbox" :disabled="isMe(u)" />
                      Аккаунт активен
                    </label>
                    <label class="check">
                      <input v-model="form.is_superuser" type="checkbox" :disabled="isMe(u)" />
                      Администратор
                    </label>
                    <label class="check">
                      <input v-model="form.is_verified" type="checkbox" />
                      Почта подтверждена
                    </label>
                  </div>

                  <p v-if="isMe(u)" class="u-hint">
                    Это ваша учётная запись: отключить её или снять права администратора нельзя.
                  </p>
                  <p class="u-hint">Имя и фамилию через API изменить нельзя.</p>
                  <p v-if="errors.general" class="ad-error">{{ errors.general }}</p>

                  <div class="ad-actions">
                    <button class="btn btn-cancel ad-btn-sm" type="button" :disabled="saving" @click="cancelEdit">Отмена</button>
                    <button class="btn btn-confirm ad-btn-sm" type="submit" :disabled="saving">
                      {{ saving ? 'Сохраняем…' : 'Сохранить' }}
                    </button>
                  </div>
                </form>
              </td>
            </tr>

            <!-- Обычная строка -->
            <tr v-else class="ad-row">
              <td class="col-id">{{ u.id }}</td>
              <td class="ad-name">{{ u.email }}</td>
              <td>{{ fullName(u) }}</td>
              <td>
                <span class="ad-tag" :class="{ 'ad-tag-on': u.is_superuser }">
                  {{ u.is_superuser ? 'Администратор' : 'Пользователь' }}
                </span>
              </td>
              <td>
                <span class="ad-tag" :class="{ 'ad-tag-on': u.is_active }">
                  {{ u.is_active ? 'Активен' : 'Отключён' }}
                </span>
              </td>
              <td>
                <span class="ad-tag" :class="{ 'ad-tag-on': u.is_verified }">
                  {{ u.is_verified ? 'Подтверждена' : 'Не подтверждена' }}
                </span>
              </td>
              <td class="col-actions">
                <div class="ad-actions">
                  <button class="ad-icon-btn" type="button" title="Редактировать" aria-label="Редактировать" @click="startEdit(u)">
                    <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20l4-1 11-11-3-3L5 16l-1 4z" /><path d="M14 6l3 3" /></svg>
                  </button>
                  <button
                    class="ad-icon-btn"
                    type="button"
                    :title="isMe(u) ? 'Свою учётную запись удалить нельзя' : 'Удалить'"
                    aria-label="Удалить"
                    :disabled="isMe(u)"
                    @click="askDelete(u)"
                  >
                    <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16" /><path d="M9 7V4h6v3" /><path d="M6 7l1 13h10l1-13" /><path d="M10 11v6M14 11v6" /></svg>
                  </button>
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>

      <p v-else class="ad-state">
        {{ users.length === 0 ? 'Пользователей пока нет.' : 'По вашему запросу ничего не найдено.' }}
      </p>

      <AppPagination :page="page" :pages="pages" @change="page = $event" />
    </template>

    <ConfirmDialog
      :open="!!deleteTarget"
      :title="deleteTarget ? `Удалить пользователя ${deleteTarget.email}?` : ''"
      text="Учётная запись будет удалена безвозвратно."
      confirm-text="Удалить"
      cancel-text="Отмена"
      :loading="deleting"
      @confirm="confirmDelete"
      @cancel="deleteTarget = null"
    />
  </section>
</template>

<style scoped>
.u-form { display: flex; flex-direction: column; gap: 1rem; padding: 0.4rem 0.2rem; }
.u-form h3 { font-size: 1.25rem; }
.u-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); gap: 1rem; }
.u-field { display: flex; flex-direction: column; gap: 0.35rem; }
.u-field label { font-weight: 600; font-size: 0.95rem; }
.u-checks { display: flex; flex-wrap: wrap; gap: 0.6rem 1.75rem; }
.check { display: inline-flex; align-items: center; gap: 0.5rem; font-weight: 500; cursor: pointer; }
.check input { width: 1.1rem; height: 1.1rem; accent-color: var(--green-dark); cursor: pointer; }
.check input:disabled { cursor: not-allowed; }
.u-hint { font-size: 0.9rem; opacity: 0.8; }
</style>