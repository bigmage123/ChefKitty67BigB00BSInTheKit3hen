<script setup>
import { ref, reactive, nextTick, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api, ApiError } from '../api'
import { showNotice } from '../notice'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import IngredientPicker from '../components/IngredientPicker.vue'

const router = useRouter()

/* ---------- поля формы ---------- */
const title = ref('')
const description = ref('')
const cookingTime = ref('')
const difficulty = ref(0) // 0 = ещё не выбрана
const cuisineId = ref('')
const allergenIds = ref([])
const recipeIngredients = ref([])
const picker = ref(null)

/* ---------- справочники ---------- */
const cuisines = ref([])
const allergens = ref([])
const ingredients = ref([])
const refsLoading = ref(true)
const refsError = ref('')

async function loadRefs() {
  refsLoading.value = true
  refsError.value = ''
  try {
    const params = { skip: 0, limit: 1000 }
    const [c, a, i] = await Promise.all([
      api('/cuisines/', { params }),
      api('/allergens/', { params }),
      api('/ingredients/', { params }),
    ])
    cuisines.value = c
    allergens.value = a
    ingredients.value = i
  } catch (e) {
    if (!(e instanceof ApiError && e.status === 401)) {
      refsError.value = 'Не удалось загрузить справочники. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
    }
  } finally {
    refsLoading.value = false
  }
}
onMounted(loadRefs)

/* ---------- проверка формы ---------- */
const errors = reactive({
  title: '',
  description: '',
  cookingTime: '',
  difficulty: '',
  cuisine: '',
  ingredients: '',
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
  errors.cuisine = cuisineId.value ? '' : 'Выберите кухню'

  if (picker.value?.hasPending) {
    errors.ingredients = 'Укажите количество выбранного ингредиента и нажмите «Добавить»'
  } else if (recipeIngredients.value.length === 0) {
    errors.ingredients = 'Добавьте хотя бы один ингредиент'
  } else {
    errors.ingredients = ''
  }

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
    const created = await api('/recipes/', {
      method: 'POST',
      body: {
        title: title.value.trim(),
        description: description.value.trim(),
        cooking_time: Number(cookingTime.value),
        difficulty: difficulty.value,
        cuisine_id: Number(cuisineId.value),
        allergen_ids: allergenIds.value,
        ingredients: recipeIngredients.value.map((i) => ({
          ingredient_id: i.ingredient_id,
          quantity: i.quantity,
          measurement: i.measurement,
        })),
      },
    })
    showNotice('Рецепт успешно создан')
    router.push(created && created.id ? `/recipes/${created.id}` : '/')
  } catch (e) {
    if (e instanceof ApiError && e.status === 422) {
      errors.form = 'Сервер не принял данные. Проверьте, что все поля заполнены правильно.'
    } else if (e instanceof ApiError && e.status === 403) {
      errors.form = 'Недостаточно прав для создания рецепта.'
    } else if (!(e instanceof ApiError && e.status === 401)) {
      errors.form = 'Не удалось сохранить рецепт. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
    }
  } finally {
    saving.value = false
  }
}

/* ---------- отмена ---------- */
const cancelOpen = ref(false)

function leave() {
  cancelOpen.value = false
  router.push('/')
}
</script>

<template>
  <main class="create-page">
    <div class="card">
      <h1 class="card-title">Создать рецепт</h1>

      <p v-if="refsLoading" class="card-state">Загружаем справочники…</p>

      <div v-else-if="refsError" class="card-state">
        <p class="card-state-error">{{ refsError }}</p>
        <button class="btn btn-neutral" type="button" @click="loadRefs">Повторить</button>
      </div>

      <form v-else class="form" novalidate @submit.prevent="onSubmit">
        <!-- Название -->
        <div class="field">
          <label for="r-title">Название</label>
          <input
            id="r-title"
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
          <label for="r-desc">Описание (порядок приготовления)</label>
          <textarea
            id="r-desc"
            v-model="description"
            rows="8"
            :class="{ invalid: errors.description }"
            @input="errors.description = ''"
          ></textarea>
          <p v-if="errors.description" class="field-error">{{ errors.description }}</p>
        </div>

        <!-- Время и сложность в одну строку -->
        <div class="row">
          <div class="field field-time">
            <label for="r-time">Время приготовления</label>
            <div class="time-wrap">
              <input
                id="r-time"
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

        <!-- Кухня -->
        <div class="field">
          <label for="r-cuisine">Кухня</label>
          <select
            id="r-cuisine"
            v-model="cuisineId"
            :class="{ invalid: errors.cuisine }"
            @change="errors.cuisine = ''"
          >
            <option value="" disabled>Выберите кухню</option>
            <option v-for="c in cuisines" :key="c.id" :value="c.id">{{ c.name }}</option>
          </select>
          <p v-if="cuisines.length === 0" class="hint">Справочник кухонь пока пуст. Кухни добавляет администратор.</p>
          <p v-if="errors.cuisine" class="field-error">{{ errors.cuisine }}</p>
        </div>

        <!-- Аллергены -->
        <div class="field">
          <span class="label">Аллергены <span class="label-hint">(если есть)</span></span>
          <div v-if="allergens.length" class="pills">
            <label v-for="al in allergens" :key="al.id" class="pill" :class="{ on: allergenIds.includes(al.id) }">
              <input v-model="allergenIds" type="checkbox" :value="al.id" />
              {{ al.name }}
            </label>
          </div>
          <p v-else class="hint">Справочник аллергенов пока пуст. Аллергены добавляет администратор.</p>
        </div>

        <!-- Ингредиенты -->
        <div class="field">
          <span class="label">Ингредиенты</span>
          <p class="hint">Начните вводить название. Если нужного ингредиента нет в списке, добавьте новый.</p>
          <IngredientPicker
            ref="picker"
            v-model="recipeIngredients"
            :ingredients="ingredients"
            :error="errors.ingredients"
            @update-ingredients="ingredients = $event"
            @clear-error="errors.ingredients = ''"
          />
        </div>

        <p v-if="errors.form" class="field-error form-error" role="alert">{{ errors.form }}</p>

        <div class="form-actions">
          <button class="btn btn-cancel" type="button" :disabled="saving" @click="cancelOpen = true">Отмена</button>
          <button class="btn btn-confirm" type="submit" :disabled="saving">
            {{ saving ? 'Сохраняем…' : 'Сохранить' }}
          </button>
        </div>
      </form>
    </div>

    <ConfirmDialog
      :open="cancelOpen"
      title="Отменить создание рецепта?"
      text="Введённые данные будут потеряны. Продолжить?"
      confirm-text="Продолжить"
      cancel-text="Вернуться к форме"
      @confirm="leave"
      @cancel="cancelOpen = false"
    />
  </main>
</template>

<style scoped>
.create-page {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 2rem 2rem 3rem;
  display: flex;
  justify-content: center;
}

/* Без overflow: hidden, иначе обрежутся выпадающие подсказки */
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
.label-hint { opacity: 0.75; font-size: 0.95rem; }

.field input[type='text'],
.field input[type='number'],
.field textarea,
.field select {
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
.field textarea:focus,
.field select:focus { border-color: var(--orange); }
.field .invalid { border-color: #ffb59e; }

.field select {
  appearance: none;
  -webkit-appearance: none;
  cursor: pointer;
  padding-right: 2.5rem;
  background: var(--offwhite) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8' fill='none' stroke='%23401f1a' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M1 1.5l5 5 5-5'/%3E%3C/svg%3E") no-repeat right 1.1rem center;
}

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

/* Аллергены: кнопки-галочки */
.pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  max-height: 8.7rem;          /* примерно 3 ряда капсул, дальше скролл */
  overflow-y: auto;
  padding: 3px 0.5rem 3px 3px; /* запас, чтобы рамка и обводка фокуса не обрезались, и чтобы скролл не налезал на капсулы */
  scrollbar-width: thin;
  scrollbar-color: var(--orange) transparent;
}
.pill {
  position: relative;
  display: inline-flex;
  align-items: center;
  padding: 0.35rem 1.1rem;
  border: 2px solid var(--orange);
  border-radius: var(--radius-btn);
  font-weight: 600;
  font-size: 0.95rem;
  cursor: pointer;
  user-select: none;
  transition: background 0.15s ease, color 0.15s ease;
}
.pill:hover { background: rgba(246, 154, 69, 0.3); }
.pill.on { background: var(--orange); color: var(--text); }
.pill input { position: absolute; opacity: 0; pointer-events: none; }

.hint { font-size: 0.95rem; opacity: 0.8; }
.field-error { color: #ffb59e; font-size: 0.95rem; font-weight: 600; }
.form-error { text-align: center; }

/* Отмена (красная) рядом с подтверждением (зелёная) */
.form-actions { display: flex; justify-content: flex-end; gap: 0.75rem; margin-top: 0.5rem; }
.form-actions .btn { min-width: 9rem; border: 2px solid rgba(71, 42, 17, 0.166); }
</style>