import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import VerifyEmailView from '../views/VerifyEmailView.vue'
import ResendVerificationView from '../views/ResendVerificationView.vue'
import ForgotPasswordView from '../views/ForgotPasswordView.vue'
import ResetPasswordView from '../views/ResetPasswordView.vue'
import RecipeView from '../views/RecipeView.vue'
import RecipeCreateView from '../views/RecipeCreateView.vue'
import RecipeEditView from '../views/RecipeEditView.vue'
import ProfileView from '../views/ProfileView.vue'
import AdminView from '../views/AdminView.vue'
import PlaceholderView from '../views/PlaceholderView.vue'
import NotFoundView from '../views/NotFoundView.vue'
import { isAuthenticated, isAdmin } from '../auth'
import { showNotice } from '../notice'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'home', component: HomeView },

    { path: '/login', name: 'login', component: LoginView, meta: { hideMenu: true, guestOnly: true } },
    { path: '/register', name: 'register', component: RegisterView, meta: { hideMenu: true, guestOnly: true } },
    { path: '/resend-verification', name: 'resend-verification', component: ResendVerificationView, meta: { hideMenu: true, guestOnly: true } },
    { path: '/forgot-password', name: 'forgot-password', component: ForgotPasswordView, meta: { hideMenu: true, guestOnly: true } },

    // Страницы по ссылке из письма: открываются и гостю, и вошедшему
    { path: '/verify-email', name: 'verify-email', component: VerifyEmailView, meta: { hideMenu: true } },
    { path: '/reset-password', name: 'reset-password', component: ResetPasswordView, meta: { hideMenu: true } },

    { path: '/recipes/new', name: 'recipe-new', component: RecipeCreateView, meta: { requiresAuth: true } },
    { path: '/recipes/:id/edit', name: 'recipe-edit', component: RecipeEditView, meta: { requiresAuth: true } },
    { path: '/recipes/:id', name: 'recipe', component: RecipeView },

    { path: '/profile', name: 'profile', component: ProfileView, meta: { requiresAuth: true } },

    // Администрирование: /admin (выбор раздела) и /admin/<раздел>
    { path: '/admin/:section?', name: 'admin', component: AdminView, meta: { requiresAuth: true, requiresAdmin: true } },

    // Временная заглушка: заменим настоящей страницей, когда будут детали от бэкенда
    { path: '/diet', component: PlaceholderView, meta: { title: 'Рацион с ИИ', requiresAuth: true } },

    // Любой другой адрес — страница 404
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
  ],
})

// «Охранник»: срабатывает перед каждым переходом на страницу
router.beforeEach((to) => {
  // Гость на закрытой странице -> на вход, а после входа вернём его обратно
  if (to.meta.requiresAuth && !isAuthenticated.value) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  // Вошедший, но не администратор, на странице администратора -> на главную
  if (to.meta.requiresAdmin && !isAdmin.value) {
    showNotice('Недостаточно прав доступа')
    return { path: '/' }
  }
  // Вошедшему не нужны страницы входа и регистрации
  if (to.meta.guestOnly && isAuthenticated.value) {
    return { path: '/' }
  }
})

export default router