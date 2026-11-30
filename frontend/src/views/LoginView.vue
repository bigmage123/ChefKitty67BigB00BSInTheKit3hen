<script setup>
import { ref, reactive } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { login } from '../auth'
import { ApiError } from '../api'

const route = useRoute()
const router = useRouter()

const email = ref('')
const password = ref('')
const showPassword = ref(false)
const loading = ref(false)
const unverified = ref(false) // true, если email ещё не подтверждён
const errors = reactive({ email: '', password: '', form: '' })

function errorMessage(e) {
  if (e instanceof ApiError) {
    if (e.status === 400 || e.status === 401) return 'Неверный email или пароль.'
    if (e.status === 422) return 'Проверьте правильность введённого email.'
  }
  return 'Не удалось войти. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
}

async function onSubmit() {
  errors.email = email.value.trim() ? '' : 'Укажите email'
  errors.password = password.value ? '' : 'Введите пароль'
  errors.form = ''
  unverified.value = false
  if (errors.email || errors.password) return

  loading.value = true
  try {
    await login(email.value.trim(), password.value)
    // Если нас сюда перекинули с закрытой страницы — вернёмся на неё, иначе на главную
    const r = route.query.redirect
    const target = typeof r === 'string' && r.startsWith('/') && !r.startsWith('//') ? r : '/'
    router.push(target)
  } catch (e) {
    if (e instanceof ApiError && (e.status === 403 || e.detail === 'LOGIN_USER_NOT_VERIFIED')) {
      unverified.value = true
    } else {
      errors.form = errorMessage(e)
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="auth-page">
    <div class="auth-card">
      <h1 class="auth-title">Вход</h1>

      <form class="auth-form" novalidate @submit.prevent="onSubmit">
        <div class="form-field">
          <label for="login-email">Электронная почта</label>
          <input
            id="login-email"
            v-model="email"
            type="email"
            autocomplete="username"
            :class="{ invalid: errors.email }"
            @input="errors.email = ''"
          />
          <p v-if="errors.email" class="field-error">{{ errors.email }}</p>
        </div>

        <div class="form-field">
          <label for="login-password">Пароль</label>
          <div class="password-wrap">
            <input
              id="login-password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="current-password"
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
          <RouterLink to="/forgot-password" class="forgot">Забыли пароль?</RouterLink>
        </div>

        <p v-if="errors.form" class="form-error" role="alert">{{ errors.form }}</p>

        <p v-if="unverified" class="form-error" role="alert">
          Email не подтверждён. Проверьте почту или
          <RouterLink
            :to="{ path: '/resend-verification', query: { email: email.trim() } }"
            class="inline-link"
          >отправьте письмо повторно</RouterLink>.
        </p>

        <button class="btn submit-btn" type="submit" :disabled="loading">
          {{ loading ? 'Входим…' : 'Войти' }}
        </button>
      </form>

      <p class="auth-footer">
        Нет аккаунта? <RouterLink to="/register">Зарегистрируйтесь</RouterLink>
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
  overflow: hidden; /* чтобы цветные полосы не вылезали за скруглённые углы */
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

.forgot {
  align-self: flex-start;
  margin-top: 0.15rem;
  font-size: 0.95rem;
  text-decoration: underline;
}
.forgot:hover { opacity: 0.8; }

.field-error,
.form-error { color: #ffb59e; font-size: 0.95rem; font-weight: 600; }
.inline-link { text-decoration: underline; }
.inline-link:hover { opacity: 0.85; }

.submit-btn {
  width: 100%;
  background: var(--orange);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-top: 0.4rem;
}

.auth-footer {
  background: var(--accent);
  text-align: center;
  font-size: 1.2rem;
  padding: 1.5rem 1rem 1.75rem;
}
.auth-footer a { text-decoration: underline; }
.auth-footer a:hover { opacity: 0.85; }
</style>