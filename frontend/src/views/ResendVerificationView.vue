<script setup>
import { ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { api, ApiError } from '../api'
import { useCooldown } from '../cooldown'
import AuthCard from '../components/AuthCard.vue'

const route = useRoute()
const { left, start } = useCooldown(60)

const email = ref(typeof route.query.email === 'string' ? route.query.email : '')
const sent = ref(false)
const loading = ref(false)
const error = ref('')

async function onSubmit() {
  if (loading.value || left.value > 0) return
  error.value = email.value.trim() ? '' : 'Укажите email'
  if (error.value) return

  loading.value = true
  try {
    await api('/auth/request-verify-token', {
      method: 'POST',
      body: { email: email.value.trim() },
    })
    sent.value = true
    start()
  } catch (e) {
    if (e instanceof ApiError && e.status === 422) {
      error.value = 'Проверьте правильность введённого email.'
    } else {
      error.value = 'Не удалось отправить письмо. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthCard title="Подтверждение почты">
    <form class="ac-form" novalidate @submit.prevent="onSubmit">
      <p class="ac-info">
        Укажите email, который вы использовали при регистрации, и мы отправим письмо со ссылкой для подтверждения.
      </p>

      <div class="ac-field">
        <label for="rv-email">Электронная почта</label>
        <input
          id="rv-email"
          v-model="email"
          type="email"
          autocomplete="username"
          :class="{ invalid: error }"
          @input="error = ''"
        />
        <p v-if="error" class="ac-error">{{ error }}</p>
      </div>

      <p v-if="sent" class="ac-info" role="status">
        Если аккаунт требует подтверждения, на указанный email отправлено новое письмо.
      </p>

      <button class="btn ac-btn" type="submit" :disabled="loading || left > 0">
        <template v-if="loading">Отправляем…</template>
        <template v-else-if="left > 0">Отправить ещё раз ({{ left }} с)</template>
        <template v-else-if="sent">Отправить ещё раз</template>
        <template v-else>Отправить письмо</template>
      </button>
    </form>

    <template #footer>
      <RouterLink to="/login">Вернуться ко входу</RouterLink>
    </template>
  </AuthCard>
</template>