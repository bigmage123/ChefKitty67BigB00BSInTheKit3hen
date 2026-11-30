import { reactive, computed } from 'vue'
import { api, ApiError } from './api'

const TOKEN_KEY = 'access_token'

// Общее состояние: доступно из любого компонента
export const auth = reactive({
  token: localStorage.getItem(TOKEN_KEY),
  user: null, // сюда кладём данные из GET /api/users/me
})

export const isAuthenticated = computed(() => !!auth.token)
export const isAdmin = computed(() => !!auth.user?.is_superuser)

export const userName = computed(() => {
  if (!auth.user) return ''
  return [auth.user.first_name, auth.user.last_name].filter(Boolean).join(' ') || auth.user.email
})

export function setToken(token) {
  auth.token = token
  localStorage.setItem(TOKEN_KEY, token)
}

export function logout() {
  auth.token = null
  auth.user = null
  localStorage.removeItem(TOKEN_KEY)
}

// Загружает данные текущего пользователя. Если токен устарел (401) — выходит из аккаунта.
export async function loadUser() {
  if (!auth.token) return
  try {
    auth.user = await api('/users/me', { skipAuthRedirect: true })
  } catch (e) {
    if (e instanceof ApiError && e.status === 401) logout()
  }
}

// Вход: отправляем email и пароль, сохраняем токен, подгружаем пользователя.
export async function login(email, password) {
  const data = await api('/auth/login', {
    method: 'POST',
    form: { username: email, password },
  })
  setToken(data.access_token)
  await loadUser()
}