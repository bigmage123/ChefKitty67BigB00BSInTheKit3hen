<script setup>
import { ref, reactive } from 'vue'
import { RouterLink } from 'vue-router'
import { api, ApiError } from '../api'

const firstName = ref('')
const lastName = ref('')
const email = ref('')
const password = ref('')
const password2 = ref('')
const showPassword = ref(false)
const showPassword2 = ref(false)
const loading = ref(false)
const done = ref(false) // true, когда регистрация прошла успешно
const errors = reactive({ firstName: '', lastName: '', email: '', password: '', password2: '', form: '' })

function serverError(e) {
  if (e instanceof ApiError) {
    if (e.status === 400) {
      if (e.detail === 'REGISTER_USER_ALREADY_EXISTS') {
        return { field: 'email', text: 'Пользователь с таким email уже зарегистрирован.' }
      }
      if (e.detail && e.detail.code === 'REGISTER_INVALID_PASSWORD') {
        return { field: 'password', text: e.detail.reason || 'Пароль не подходит. Придумайте другой.' }
      }
    }
    if (e.status === 422) {
      return { field: 'form', text: 'Проверьте правильность введённых данных, особенно email.' }
    }
  }
  return { field: 'form', text: 'Не удалось зарегистрироваться. Проверьте, что бэкенд запущен, и попробуйте ещё раз.' }
}

async function onSubmit() {
  errors.firstName = firstName.value.trim() ? '' : 'Укажите имя'
  errors.lastName = lastName.value.trim() ? '' : 'Укажите фамилию'
  errors.email = email.value.trim() ? '' : 'Укажите email'
  errors.password = password.value ? '' : 'Придумайте пароль'
  if (!password2.value) errors.password2 = 'Повторите пароль'
  else if (password.value !== password2.value) errors.password2 = 'Пароли не совпадают'
  else errors.password2 = ''
  errors.form = ''

  if (Object.values(errors).some(Boolean)) return

  loading.value = true
  try {
    await api('/auth/register', {
      method: 'POST',
      body: {
        email: email.value.trim(),
        password: password.value,
        first_name: firstName.value.trim(),
        last_name: lastName.value.trim(),
      },
    })
    done.value = true
  } catch (e) {
    const { field, text } = serverError(e)
    errors[field] = text
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="auth-page">
    <div class="auth-card">
      <h1 class="auth-title">Регистрация</h1>

      <!-- Сообщение после успешной регистрации -->
      <div v-if="done" class="auth-done">
        <p class="done-title">Регистрация завершена</p>
        <p>
          Проверьте почту и подтвердите email: мы отправили письмо со ссылкой на адрес
          <strong>{{ email.trim() }}</strong>. Войти можно будет после подтверждения.
        </p>
        <p class="done-small">
          Письмо не пришло?
          <RouterLink :to="{ path: '/resend-verification', query: { email: email.trim() } }">Отправить ещё раз</RouterLink>
        </p>
        <RouterLink to="/login" class="btn submit-btn">Перейти ко входу</RouterLink>
      </div>

      <form v-else class="auth-form" novalidate @submit.prevent="onSubmit">
        <div class="form-field">
          <label for="reg-first">Имя</label>
          <input
            id="reg-first"
            v-model="firstName"
            type="text"
            autocomplete="given-name"
            :class="{ invalid: errors.firstName }"
            @input="errors.firstName = ''"
          />
          <p v-if="errors.firstName" class="field-error">{{ errors.firstName }}</p>
        </div>

        <div class="form-field">
          <label for="reg-last">Фамилия</label>
          <input
            id="reg-last"
            v-model="lastName"
            type="text"
            autocomplete="family-name"
            :class="{ invalid: errors.lastName }"
            @input="errors.lastName = ''"
          />
          <p v-if="errors.lastName" class="field-error">{{ errors.lastName }}</p>
        </div>

        <div class="form-field">
          <label for="reg-email">Электронная почта</label>
          <input
            id="reg-email"
            v-model="email"
            type="email"
            autocomplete="username"
            :class="{ invalid: errors.email }"
            @input="errors.email = ''"
          />
          <p v-if="errors.email" class="field-error">{{ errors.email }}</p>
        </div>

        <div class="form-field">
          <label for="reg-password">Пароль</label>
          <div class="password-wrap">
            <input
              id="reg-password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="new-password"
              :class="{ invalid: errors.password }"
              @input="errors.password = ''"
            />
            <button
              class="eye-btn"
              type="button"
              :aria-label="showPassword ? 'Скрыть пароль' : 'Показать пароль'"
              @click="showPassword = !showPassword"
            >
              <svg v-if="showPassword" class="icon" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" />
                <circle cx="12" cy="12" r="3" />
              </svg>
              <svg v-else class="icon" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M3 10c3 4.5 15 4.5 18 0" />
                <path d="M7 14.5l-1.5 2.5M12 15.5V18.5M17 14.5l1.5 2.5" />
              </svg>
            </button>
          </div>
          <p v-if="errors.password" class="field-error">{{ errors.password }}</p>
        </div>

        <div class="form-field">
          <label for="reg-password2">Повторите пароль</label>
          <div class="password-wrap">
            <input
              id="reg-password2"
              v-model="password2"
              :type="showPassword2 ? 'text' : 'password'"
              autocomplete="new-password"
              :class="{ invalid: errors.password2 }"
              @input="errors.password2 = ''"
            />
            <button
              class="eye-btn"
              type="button"
              :aria-label="showPassword2 ? 'Скрыть пароль' : 'Показать пароль'"
              @click="showPassword2 = !showPassword2"
            >
              <svg v-if="showPassword2" class="icon" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" />
                <circle cx="12" cy="12" r="3" />
              </svg>
              <svg v-else class="icon" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M3 10c3 4.5 15 4.5 18 0" />
                <path d="M7 14.5l-1.5 2.5M12 15.5V18.5M17 14.5l1.5 2.5" />
              </svg>
            </button>
          </div>
          <p v-if="errors.password2" class="field-error">{{ errors.password2 }}</p>
        </div>

        <p v-if="errors.form" class="form-error" role="alert">{{ errors.form }}</p>

        <button class="btn submit-btn" type="submit" :disabled="loading">
          {{ loading ? 'Создаём аккаунт…' : 'Зарегистрироваться' }}
        </button>
      </form>

      <p class="auth-footer">
        Уже есть аккаунт? <RouterLink to="/login">Войдите</RouterLink>
      </p>
    </div>
  </main>
</template>

<style scoped>
.auth-page {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 2.5rem 2rem 3rem;
  display: flex;
  justify-content: center;
}

.auth-card {
  width: 100%;
  max-width: 38rem;
  border-radius: var(--radius-block);
  overflow: hidden;
  background: var(--form-bg);
  color: var(--offwhite);
}

.auth-title {
  background: var(--accent);
  text-align: center;
  font-size: 2.3rem;
  padding: 1rem 1.5rem;
}

.auth-form {
  padding: 2.25rem 2.75rem 2.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.4rem;
}

.form-field { display: flex; flex-direction: column; gap: 0.4rem; }
.form-field label { font-size: 1.05rem; }

.form-field input {
  width: 100%;
  padding: 0.7rem 1.1rem;
  border: 2px solid transparent;
  border-radius: var(--radius-card);
  background: var(--offwhite);
  color: var(--text);
  font-size: 1rem;
  outline: none;
}
.form-field input:focus { border-color: var(--orange); }
.form-field input.invalid { border-color: #ffb59e; }

.password-wrap { position: relative; }
.password-wrap input { padding-right: 3rem; }
.eye-btn {
  position: absolute;
  top: 50%;
  right: 0.5rem;
  transform: translateY(-50%);
  width: 2.2rem;
  height: 2.2rem;
  border: none;
  border-radius: 50%;
  background: none;
  color: var(--text);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.eye-btn:hover { background: rgba(64, 31, 26, 0.1); }
.eye-btn .icon { width: 1.3rem; height: 1.3rem; }

.field-error,
.form-error { color: #ffb59e; font-size: 0.95rem; font-weight: 600; }

.submit-btn {
  width: 100%;
  background: var(--orange);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-top: 0.4rem;
}

/* Сообщение об успешной регистрации */
.auth-done {
  padding: 2.5rem 2.75rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  text-align: center;
  font-size: 1.1rem;
}
.done-title { font-family: var(--font-head); font-size: 1.6rem; font-weight: 700; }
.done-small { font-size: 1rem; }
.done-small a { text-decoration: underline; }
.done-small a:hover { opacity: 0.85; }
.auth-done strong { overflow-wrap: anywhere; }

.auth-footer {
  background: var(--accent);
  text-align: center;
  font-size: 1.2rem;
  padding: 1.5rem 1rem 1.75rem;
}
.auth-footer a { text-decoration: underline; }
.auth-footer a:hover { opacity: 0.85; }
</style>