import { reactive, computed } from 'vue'

const TOKEN_KEY = 'access_token'

// Общее состояние: доступно из любого компонента
export const auth = reactive({
  token: localStorage.getItem(TOKEN_KEY),
  user: null, // сюда положим данные из GET /api/users/me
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