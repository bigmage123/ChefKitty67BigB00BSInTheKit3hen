<script setup>
import { ref, reactive, computed, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, ApiError } from '../api'
import { auth } from '../auth'
import { showNotice } from '../notice'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import NotFoundView from './NotFoundView.vue'

const route = useRoute()
const router = useRouter()

/* ---------- загрузка рецепта ---------- */
const recipe = ref(null)
const loading = ref(true)
const notFound = ref(false)
const loadError = ref('')

/* ---------- поля формы ---------- */
const title = ref('')
const description = ref('')
const cookingTime = ref('')
const difficulty = ref(0)

let requestId = 0

async function loadRecipe() {
  const current = ++requestId
  loading.value = true
  loadError.value = ''
  notFound.value = false
  recipe.value = null
  try {
    const data = await api(`/recipes/${encodeURIComponent(route.params.id)}`)
    if (current !== requestId) return

    // Править рецепт может только его автор
    if (!auth.user || !data.author || auth.user.id !== data.author.id) {
      showNotice('Редактировать рецепт может только его автор')
      router.replace(`/recipes/${data.id}`)
      return
    }

    recipe.value = data
    title.value = data.title
    description.value = data.description || ''
    cookingTime.value = String(data.cooking_time)
    difficulty.value = data.difficulty
  } catch (e) {
    if (current !== requestId) return
    if (e instanceof ApiError && (e.status === 404 || e.status === 422)) {
      notFound.value = true
    } else if (!(e instanceof ApiError && e.status === 401)) {
      loadError.value = 'Не удалось загрузить рецепт. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
    }
  } finally {
    if (current === requestId) loading.value = false
  }
}

watch(
  () => route.params.id,
  (id) => {
    if (id) loadRecipe()
  },
  { immediate: true },
)

/* ---------- есть ли изменения ---------- */
const hasChanges = computed(() => {
  if (!recipe.value) return false
  return (
    title.value.trim() !== recipe.value.title ||
    description.value.trim() !== (recipe.value.description || '').trim() ||
    Number(cookingTime.value) !== recipe.value.cooking_time ||
    difficulty.value !== recipe.value.difficulty
  )
})

/* ---------- проверка формы ---------- */
const errors = reactive({
  title: '',
  description: '',
  cookingTime: '',
  difficulty: '',
  form: '',
})

function validate() {
  errors.title = title.value.trim() ? '' : 'Укажите название рецепта'
  errors.description = description.value.trim() ? '' : 'Опишите порядок приготовления'

  const raw = String(cookingTime.value).trim()
  const t = Number(raw)
  if (!raw) errors.cookingTime = 'Укажите время приготовления'
  else if (!Number.isInteger(t) || t <= 0) errors.cookingTime = 'Время должно быть целым числом больше нуля'
  else errors.cookingTime = ''

  errors.difficulty = difficulty.value ? '' : 'Выберите сложность'
  errors.form = ''
  return !Object.entries(errors).some(([key, value]) => key !== 'form' && value)
}

/* ---------- сохранение ---------- */
const saving = ref(false)

async function onSubmit() {
  if (saving.value) return
  if (!validate()) {
    await nextTick()
    document.querySelector('.field-error')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    return
  }

  saving.value = true
  try {
    await api(`/recipes/${recipe.value.id}`, {
      method: 'PUT',
      body: {
        title: title.value.trim(),
        description: description.value.trim(),
        cooking_time: Number(cookingTime.value),
        difficulty: difficulty.value,
      },
    })
    showNotice('Изменения сохранены')
    router.push(`/recipes/${recipe.value.id}`)
  } catch (e) {
    if (e instanceof ApiError && e.status === 403) {
      errors.form = 'Недостаточно прав для редактирования этого рецепта.'
    } else if (e instanceof ApiError && e.status === 404) {
      showNotice('Этот рецепт уже удалён')
      router.push('/')
    } else if (e instanceof ApiError && e.status === 422) {
      errors.form = 'Сервер не принял данные. Проверьте, что все поля заполнены правильно.'
    } else if (!(e instanceof ApiError && e.status === 401)) {
      errors.form = 'Не удалось сохранить изменения. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
    }
  } finally {
    saving.value = false
  }
}

/* ---------- отмена ---------- */
const cancelOpen = ref(false)

function onCancel() {
  if (hasChanges.value) cancelOpen.value = true
  else leave()
}

function leave() {
  cancelOpen.value = false
  router.push(`/recipes/${recipe.value.id}`)
}
</script>

<template>
  <NotFoundView v-if="notFound" />

  <main v-else class="edit-page">
    <div class="card">
      <h1 class="card-title">Редактировать рецепт</h1>

      <p v-if="loading" class="card-state">Загружаем рецепт…</p>

      <div v-else-if="loadError" class="card-state">
        <p class="card-state-error">{{ loadError }}</p>
        <button class="btn btn-neutral" type="button" @click="loadRecipe">Повторить</button>
      </div>

      <form v-else-if="recipe" class="form" novalidate @submit.prevent="onSubmit">
        <!-- Название -->
        <div class="field">
          <label for="e-title">Название</label>
          <input
            id="e-title"
            v-model="title"
            type="text"
            autocomplete="off"
            :class="{ invalid: errors.title }"
            @input="errors.title = ''"
          />
          <p v-if="errors.title" class="field-error">{{ errors.title }}</p>
        </div>

        <!-- Описание -->
        <div class="field">
          <label for="e-desc">Описание (порядок приготовления)</label>
          <textarea
            id="e-desc"
            v-model="description"
            rows="10"
            :class="{ invalid: errors.description }"
            @input="errors.description = ''"
          ></textarea>
          <p v-if="errors.description" class="field-error">{{ errors.description }}</p>
        </div>

        <!-- Время и сложность -->
        <div class="row">
          <div class="field field-time">
            <label for="e-time">Время приготовления</label>
            <div class="time-wrap">
              <input
                id="e-time"
                v-model="cookingTime"
                type="number"
                min="1"
                step="1"
                :class="{ invalid: errors.cookingTime }"
                @input="errors.cookingTime = ''"
              />
              <span class="time-unit">мин</span>
            </div>
            <p v-if="errors.cookingTime" class="field-error">{{ errors.cookingTime }}</p>
          </div>

          <div class="field">
            <span class="label">Сложность</span>
            <div class="difficulty" role="radiogroup" aria-label="Сложность">
              <button
                v-for="n in 5"
                :key="n"
                type="button"
                class="dot-btn"
                :class="{ on: n <= difficulty }"
                role="radio"
                :aria-checked="n === difficulty"
                :aria-label="`Сложность ${n} из 5`"
                @click="difficulty = n; errors.difficulty = ''"
              >
                {{ n }}
              </button>
              <span v-if="difficulty" class="difficulty-text">{{ difficulty }} из 5</span>
            </div>
            <p v-if="errors.difficulty" class="field-error">{{ errors.difficulty }}</p>
          </div>
        </div>

        <p class="info">
          Кухню, аллергены и ингредиенты после создания рецепта изменить нельзя. Если они указаны неверно, удалите рецепт и создайте его заново.
        </p>

        <p v-if="errors.form" class="field-error form-error" role="alert">{{ errors.form }}</p>

        <div class="form-actions">
          <button class="btn btn-cancel" type="button" :disabled="saving" @click="onCancel">Отмена</button>
          <button class="btn btn-confirm" type="submit" :disabled="saving || !hasChanges">
            {{ saving ? 'Сохраняем…' : 'Сохранить' }}
          </button>
        </div>
      </form>
    </div>

    <ConfirmDialog
      :open="cancelOpen"
      title="Отменить редактирование?"
      text="Изменения не будут сохранены. Продолжить?"
      confirm-text="Продолжить"
      cancel-text="Вернуться к форме"
      @confirm="leave"
      @cancel="cancelOpen = false"
    />
  </main>
</template>

<style scoped>
.edit-page {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 2rem 2rem 3rem;
  display: flex;
  justify-content: center;
}

.card {
  width: 100%;
  max-width: 50rem;
  border-radius: var(--radius-block);
  background: var(--form-bg);
  color: var(--offwhite);
}
.card-title {
  background: var(--accent);
  border-radius: var(--radius-block) var(--radius-block) 0 0;
  text-align: center;
  font-size: 2.3rem;
  padding: 1rem 1.5rem;
}

.card-state { padding: 2.5rem; text-align: center; font-size: 1.1rem; }
.card-state .btn { margin-top: 1rem; }
.card-state-error { color: #ffb59e; font-weight: 600; }

.form {
  padding: 2.25rem 2.75rem 2.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.6rem;
}

.field { display: flex; flex-direction: column; gap: 0.4rem; min-width: 0; }
.field label,
.label { font-size: 1.05rem; }

.field input[type='text'],
.field input[type='number'],
.field textarea {
  width: 100%;
  padding: 0.7rem 1.1rem;
  border: 2px solid transparent;
  border-radius: var(--radius-card);
  background: var(--offwhite);
  color: var(--text);
  font-size: 1rem;
  outline: none;
}
.field textarea { resize: vertical; line-height: 1.6; }
.field input:focus,
.field textarea:focus { border-color: var(--orange); }
.field .invalid { border-color: #ffb59e; }

.row { display: flex; flex-wrap: wrap; gap: 1.6rem 2.5rem; }
.field-time { flex: 0 0 13rem; }
.time-wrap { position: relative; }
.time-wrap input { padding-right: 3.5rem; }
.time-unit {
  position: absolute;
  top: 50%;
  right: 1.1rem;
  transform: translateY(-50%);
  color: var(--text);
  font-weight: 600;
  pointer-events: none;
}

/* Сложность: пять кружков, заполненные = выбранный уровень */
.difficulty { display: flex; align-items: center; gap: 0.5rem; min-height: 2.9rem; }
.dot-btn {
  width: 2.4rem;
  height: 2.4rem;
  border-radius: 50%;
  border: 2px solid var(--orange);
  background: transparent;
  color: var(--offwhite);
  font-family: inherit;
  font-weight: 700;
  font-size: 1rem;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}
.dot-btn:hover { background: rgba(246, 154, 69, 0.3); }
.dot-btn.on { background: var(--orange); color: var(--text); }
.difficulty-text { margin-left: 0.5rem; font-weight: 600; }

.info {
  padding: 0.9rem 1.25rem;
  background: rgba(252, 251, 247, 0.1);
  border-radius: var(--radius-card);
  font-size: 0.95rem;
}

.field-error { color: #ffb59e; font-size: 0.95rem; font-weight: 600; }
.form-error { text-align: center; }

/* Отмена (красная) рядом с подтверждением (зелёная) */
.form-actions { display: flex; justify-content: flex-end; gap: 0.75rem; margin-top: 0.5rem; }
.form-actions .btn { min-width: 9rem; border: 2px solid rgba(252, 251, 247, 0.35); }
</style>