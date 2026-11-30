import './assets/styles.css'

import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { loadUser, logout } from './auth'
import { setUnauthorizedHandler } from './api'
import { showNotice } from './notice'

// Токен устарел: выходим из аккаунта и, если страница закрытая, отправляем на вход
setUnauthorizedHandler(() => {
  logout()
  showNotice('Сеанс истёк. Войдите снова.')
  const current = router.currentRoute.value
  if (current.meta.requiresAuth) {
    router.push({ name: 'login', query: { redirect: current.fullPath } })
  }
})

const app = createApp(App)

// Сначала узнаём, кто вошёл, и только потом включаем роутер и показываем сайт
loadUser().finally(() => {
  app.use(router)
  app.mount('#app')
})