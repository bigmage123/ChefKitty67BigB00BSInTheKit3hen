<script setup>
import { ref, onMounted } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { api, ApiError } from '../api'
import AuthCard from '../components/AuthCard.vue'

const route = useRoute()

// loading | success | already | invalid | error
const status = ref('loading')

async function run() {
  const token = typeof route.query.token === 'string' ? route.query.token : ''
  if (!token) {
    status.value = 'invalid'
    return
  }
  status.value = 'loading'
  try {
    await api('/auth/verify', { method: 'POST', body: { token } })
    status.value = 'success'
  } catch (e) {
    if (e instanceof ApiError && e.detail === 'VERIFY_USER_ALREADY_VERIFIED') {
      status.value = 'already'
    } else if (e instanceof ApiError && (e.status === 400 || e.status === 422)) {
      status.value = 'invalid'
    } else {
      status.value = 'error'
    }
  }
}

onMounted(run)
</script>

<template>
  <AuthCard title="Подтверждение почты">
    <div class="ac-text">
      <p v-if="status === 'loading'">Подтверждаем адрес…</p>

      <template v-else-if="status === 'success'">
        <p class="ac-text-title">Email подтверждён</p>
        <p>Теперь вы можете войти в аккаунт.</p>
        <RouterLink to="/login" class="btn ac-btn">Перейти ко входу</RouterLink>
      </template>

      <template v-else-if="status === 'already'">
        <p class="ac-text-title">Email уже подтверждён</p>
        <p>Этот адрес уже подтверждён, можно входить в аккаунт.</p>
        <RouterLink to="/login" class="btn ac-btn">Перейти ко входу</RouterLink>
      </template>

      <template v-else-if="status === 'invalid'">
        <p class="ac-text-title">Ссылка не подошла</p>
        <p>Ссылка могла устареть, уже быть использованной или скопироваться не полностью. Запросите новое письмо.</p>
        <RouterLink to="/resend-verification" class="btn ac-btn">Отправить письмо ещё раз</RouterLink>
      </template>

      <template v-else>
        <p class="ac-text-title">Не удалось подтвердить</p>
        <p>Проверьте, что бэкенд запущен, и попробуйте ещё раз.</p>
        <button class="btn ac-btn" type="button" @click="run">Повторить</button>
      </template>
    </div>

    <template #footer>
      <RouterLink to="/login">Вернуться ко входу</RouterLink>
    </template>
  </AuthCard>
</template>