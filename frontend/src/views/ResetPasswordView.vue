<script setup>
import { ref, reactive } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api, ApiError } from '../api'
import { showNotice } from '../notice'
import AuthCard from '../components/AuthCard.vue'
import PasswordField from '../components/PasswordField.vue'

const route = useRoute()
const router = useRouter()

const token = typeof route.query.token === 'string' ? route.query.token : ''

const password = ref('')
const password2 = ref('')
const loading = ref(false)
const badToken = ref(!token) // true, если ссылка без токена или токен не подошёл
const errors = reactive({ password: '', password2: '', form: '' })

async function onSubmit() {
  if (loading.value) return
  errors.password = password.value ? '' : 'Придумайте новый пароль'
  if (!password2.value) errors.password2 = 'Повторите пароль'
  else if (password.value !== password2.value) errors.password2 = 'Пароли не совпадают'
  else errors.password2 = ''
  errors.form = ''
  if (errors.password || errors.password2) return

  loading.value = true
  try {
    // password2 на сервер не отправляем, оно нужно только для проверки здесь
    await api('/auth/reset-password', {
      method: 'POST',
      body: { token, password: password.value },
    })
    showNotice('Пароль изменён. Войдите с новым паролем.')
    router.push('/login')
  } catch (e) {
    if (e instanceof ApiError && e.status === 400) {
      if (e.detail && e.detail.code === 'RESET_PASSWORD_INVALID_PASSWORD') {
        errors.password = e.detail.reason || 'Пароль не подходит. Придумайте другой.'
      } else {
        badToken.value = true
      }
    } else if (e instanceof ApiError && e.status === 422) {
      errors.form = 'Сервер не принял данные. Проверьте пароль и ссылку из письма.'
    } else {
      errors.form = 'Не удалось изменить пароль. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthCard title="Новый пароль">
    <div v-if="badToken" class="ac-text">
      <p class="ac-text-title">Ссылка не подошла</p>
      <p>Ссылка могла устареть, уже быть использованной или скопироваться не полностью. Запросите сброс пароля заново.</p>
      <RouterLink to="/forgot-password" class="btn ac-btn">Запросить новую ссылку</RouterLink>
    </div>

    <form v-else class="ac-form" novalidate @submit.prevent="onSubmit">
      <PasswordField
        id="rp-password"
        label="Новый пароль"
        :model-value="password"
        :error="errors.password"
        @update:model-value="password = $event; errors.password = ''"
      />
      <PasswordField
        id="rp-password2"
        label="Повторите пароль"
        :model-value="password2"
        :error="errors.password2"
        @update:model-value="password2 = $event; errors.password2 = ''"
      />

      <p v-if="errors.form" class="ac-error" role="alert">{{ errors.form }}</p>

      <button class="btn ac-btn" type="submit" :disabled="loading">
        {{ loading ? 'Сохраняем…' : 'Сохранить пароль' }}
      </button>
    </form>

    <template #footer>
      <RouterLink to="/login">Вернуться ко входу</RouterLink>
    </template>
  </AuthCard>
</template>