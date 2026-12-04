<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { auth, isAdmin, loadUser, signOut } from '../auth'
import { api, ApiError } from '../api'
import { showNotice } from '../notice'
import PasswordField from '../components/PasswordField.vue'

const router = useRouter()

const user = computed(() => auth.user)
const roleText = computed(() => (isAdmin.value ? 'Администратор' : 'Пользователь'))
const statusText = computed(() => (user.value?.is_active ? 'Активен' : 'Отключён'))

// Обновляем данные профиля при открытии страницы
onMounted(() => {
  loadUser()
})

/* ---------- смена пароля ---------- */
const showForm = ref(false)
const newPassword = ref('')
const repeatPassword = ref('')
const pwError = ref('')
const repeatError = ref('')
const formError = ref('')
const saving = ref(false)

function openForm() {
  showForm.value = true
}

function closeForm() {
  showForm.value = false
  newPassword.value = ''
  repeatPassword.value = ''
  pwError.value = ''
  repeatError.value = ''
  formError.value = ''
}

async function savePassword() {
  pwError.value = ''
  repeatError.value = ''
  formError.value = ''

  if (!newPassword.value) {
    pwError.value = 'Введите новый пароль'
    return
  }
  if (newPassword.value !== repeatPassword.value) {
    repeatError.value = 'Пароли не совпадают'
    return
  }

  saving.value = true
  try {
    await api('/users/me', { method: 'PATCH', body: { password: newPassword.value } })
    showNotice('Пароль изменён')
    closeForm()
  } catch (e) {
    if (e instanceof ApiError) {
      const reason = e.detail && typeof e.detail === 'object' ? e.detail.reason : null
      if (e.status === 400 && typeof reason === 'string') {
        pwError.value = reason
      } else if (e.status !== 401) {
        formError.value = 'Не удалось сменить пароль. Проверьте пароль и попробуйте ещё раз.'
      }
    } else {
      formError.value = 'Не удалось связаться с сервером. Попробуйте ещё раз.'
    }
  } finally {
    saving.value = false
  }
}

/* ---------- выход ---------- */
const loggingOut = ref(false)

async function handleLogout() {
  loggingOut.value = true
  await signOut()
  showNotice('Вы вышли из аккаунта')
  router.push('/login')
}
</script>

<template>
  <main class="profile-page">
    <section v-if="user" class="profile-card" aria-label="Данные профиля">
      <h1 class="profile-head">Мой профиль</h1>

      <dl class="profile-body">
        <div class="row">
          <dt>Имя</dt>
          <dd>{{ user.first_name || '—' }}</dd>
        </div>
        <div class="row">
          <dt>Фамилия</dt>
          <dd>{{ user.last_name || '—' }}</dd>
        </div>
        <div class="row">
          <dt>Электронная почта</dt>
          <dd>{{ user.email }}</dd>
        </div>
        <div class="row">
          <dt>Роль</dt>
          <dd>{{ roleText }}</dd>
        </div>
        <div class="row">
          <dt>Статус аккаунта</dt>
          <dd>{{ statusText }}</dd>
        </div>
      </dl>

      <div v-if="user.is_verified" class="profile-foot">
        <span class="tag">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M8 12.5l3 3 5-6" /></svg>
          Аккаунт подтверждён
        </span>
      </div>
    </section>

    <p v-else class="state">Не удалось загрузить данные профиля. Обновите страницу.</p>

    <!-- Смена пароля -->
    <div v-if="user" class="password-zone">
      <button v-if="!showForm" class="btn-link" type="button" @click="openForm">Сменить пароль?</button>

      <form v-else class="pw-form" novalidate @submit.prevent="savePassword">
        <h2>Новый пароль</h2>

        <PasswordField
          id="new-password"
          v-model="newPassword"
          label="Новый пароль"
          autocomplete="new-password"
          :error="pwError"
        />
        <PasswordField
          id="repeat-password"
          v-model="repeatPassword"
          label="Повторите новый пароль"
          autocomplete="new-password"
          :error="repeatError"
        />

        <p v-if="formError" class="form-error">{{ formError }}</p>

        <div class="pw-actions">
          <button class="btn btn-cancel" type="button" :disabled="saving" @click="closeForm">Отмена</button>
          <button class="btn btn-confirm" type="submit" :disabled="saving">
            {{ saving ? 'Сохраняем…' : 'Сохранить пароль' }}
          </button>
        </div>
      </form>
    </div>

    <button v-if="user" class="btn btn-accent logout-btn" type="button" :disabled="loggingOut" @click="handleLogout">
      <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4" /><path d="M16 8l4 4-4 4M20 12H9" /></svg>
      Выйти
    </button>
  </main>
</template>

<style scoped>
.profile-page {
  max-width: 44rem;
  margin: 0 auto;
  padding: 2rem 2rem 3rem;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 1.25rem;
}

/* Карточка с данными */
.profile-card {
  border-radius: var(--radius-block);
  overflow: hidden;
  background: var(--green-light);
  color: var(--text);
}
.profile-head {
  background: var(--khaki);
  color: var(--offwhite);
  text-align: center;
  font-size: 2.3rem;
  padding: 1rem 1.5rem;
}
.profile-body {
  padding: 1.5rem 2.25rem 0.5rem;
}
.row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1.5rem;
  padding: 0.85rem 0;
  border-bottom: 2px dashed rgba(64, 31, 26, 0.25);
}
.row:last-child { border-bottom: none; }
.row dt { font-size: 1.05rem; font-weight: 500; }
.row dd {
  font-size: 1.15rem;
  font-weight: 700;
  text-align: right;
  overflow-wrap: anywhere;
}

.profile-foot {
  padding: 0.75rem 2.25rem 1.75rem;
  display: flex;
  justify-content: center;
}
.tag {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.4rem 1.1rem 0.4rem 0.8rem;
  background: var(--green-dark);
  color: var(--offwhite);
  border-radius: var(--radius-btn);
  font-size: 0.95rem;
  font-weight: 600;
}
.tag .icon { width: 1.2rem; height: 1.2rem; }

/* Смена пароля */
.password-zone { display: flex; flex-direction: column; align-items: center; }

.pw-form {
  width: 100%;
  background: var(--cream);
  border-radius: var(--radius-block);
  padding: 1.75rem 2.25rem 2rem;
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
}
.pw-form h2 { font-size: 1.6rem; }

/* PasswordField рассчитан на тёмный фон: на светлом делаем ошибки красными */
.pw-form :deep(.pf-error) { color: var(--red-dark); }
.pw-form :deep(.pf-wrap input.invalid) { border-color: var(--red-dark); }
.pw-form :deep(.pf-wrap input) { border-color: var(--green-light); }
.pw-form :deep(.pf-wrap input:focus) { border-color: var(--caramel-dark); }

.form-error { color: var(--red-dark); font-weight: 600; font-size: 0.95rem; }

.pw-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  margin-top: 0.5rem;
}

/* Выход */
.logout-btn { align-self: center; padding: 0.8rem 2.5rem; width: 40%; }
.logout-btn .icon { width: 1.2rem; height: 1.2rem; }

.state {
  background: var(--cream);
  border-radius: var(--radius-block);
  padding: 2rem;
  text-align: center;
  font-size: 1.05rem;
}
</style>