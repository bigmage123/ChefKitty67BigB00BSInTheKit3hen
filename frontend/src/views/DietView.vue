<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { api, ApiError } from '../api'
import StepSlider from '../components/StepSlider.vue'

const MAX_COMMENT = 2000

const MEAL_OPTIONS = [
  { key: 'breakfast', label: 'Завтрак' },
  { key: 'lunch', label: 'Обед' },
  { key: 'dinner', label: 'Ужин' },
  { key: 'snacks', label: 'Перекусы' },
]

/* ---------- справочники ---------- */
const cuisines = ref([])
const allergens = ref([])
const refsLoading = ref(true)
const refsError = ref('')

async function loadRefs() {
  refsLoading.value = true
  refsError.value = ''
  try {
    const params = { skip: 0, limit: 1000 }
    const [c, a] = await Promise.all([
      api('/cuisines/', { params }),
      api('/allergens/', { params }),
    ])
    cuisines.value = c
    allergens.value = a
  } catch (e) {
    if (!(e instanceof ApiError && e.status === 401)) {
      refsError.value = 'Не удалось загрузить кухни и аллергены. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
    }
  } finally {
    refsLoading.value = false
  }
}
onMounted(loadRefs)

/* ---------- поля формы ---------- */
const cuisineId = ref('')
const allergenIds = ref([])
const days = ref(7)
const meals = reactive({ breakfast: true, lunch: true, dinner: true, snacks: false })
const snacksPerDay = ref(1)
const comment = ref('')

const cuisineError = ref('')
const mealsError = ref('')

function daysWord(n) {
  const last2 = n % 100
  const last = n % 10
  if (last2 >= 11 && last2 <= 14) return 'дней'
  if (last === 1) return 'день'
  if (last >= 2 && last <= 4) return 'дня'
  return 'дней'
}

/* ---------- запрос к ИИ ---------- */
const loading = ref(false)
const error = ref('')
const result = ref(null) // массив блюд из ответа бэкенда
const activeDay = ref(1)
const elapsed = ref(0)

let requestId = 0
let timer = null

function startTimer() {
  elapsed.value = 0
  clearInterval(timer)
  timer = setInterval(() => {
    elapsed.value += 1
  }, 1000)
}
function stopTimer() {
  clearInterval(timer)
  timer = null
}
onUnmounted(() => {
  requestId++ // ответ, который придёт позже, уже никому не нужен
  stopTimer()
})

function errorText(e) {
  if (e instanceof ApiError) {
    switch (e.status) {
      case 401:
        return '' // вход обработает main.js
      case 403:
        return 'Составлять рацион могут только пользователи с подтверждённой почтой. Проверьте, что вы подтвердили email.'
      case 404:
        return 'Эта функция пока недоступна на сервере. Попробуйте позже.'
      case 422:
        return 'Сервер не принял параметры. Проверьте форму и попробуйте ещё раз.'
      case 502:
        return 'Сервис ИИ вернул непонятный ответ. Попробуйте ещё раз чуть позже.'
      case 503:
        return 'Составление рациона сейчас недоступно: сервис ИИ не настроен или временно отключён. Попробуйте позже.'
      case 504:
        return 'ИИ слишком долго составлял рацион. Попробуйте ещё раз или выберите меньше дней.'
      default:
        return 'Не удалось составить рацион. Попробуйте ещё раз.'
    }
  }
  return 'Не удалось связаться с сервером. Проверьте, что бэкенд запущен, и попробуйте ещё раз.'
}

async function generate() {
  if (loading.value) return

  cuisineError.value = ''
  mealsError.value = ''
  let ok = true
  if (!cuisineId.value) {
    cuisineError.value = 'Выберите кухню'
    ok = false
  }
  if (!Object.values(meals).some(Boolean)) {
    mealsError.value = 'Выберите хотя бы один приём пищи'
    ok = false
  }
  if (!ok) return

  const cuisine = cuisines.value.find((c) => c.id === cuisineId.value)
  if (!cuisine) {
    cuisineError.value = 'Выберите кухню'
    return
  }

  const body = {
    cuisine: cuisine.name,
    days: days.value,
    include_breakfast: meals.breakfast,
    include_lunch: meals.lunch,
    include_dinner: meals.dinner,
    include_snacks: meals.snacks,
  }
  const allergenNames = allergens.value
    .filter((a) => allergenIds.value.includes(a.id))
    .map((a) => a.name)
  if (allergenNames.length) body.allergens = allergenNames
  const text = comment.value.trim()
  if (text) body.comment = text
  if (meals.snacks) body.snacks_per_day = snacksPerDay.value

  const current = ++requestId
  loading.value = true
  error.value = ''
  result.value = null
  startTimer()
  try {
    const data = await api('/meal-plans/generate', { method: 'POST', body, timeout: 90000 })
    if (current !== requestId) return
    if (!Array.isArray(data)) {
      error.value = errorText(new ApiError(502, null))
    } else if (data.length === 0) {
      error.value = 'ИИ не предложил ни одного блюда. Попробуйте ещё раз.'
    } else {
      result.value = data
      activeDay.value = Math.min(...data.map((m) => Number(m.day_number)))
    }
  } catch (e) {
    if (current !== requestId) return
    error.value = errorText(e)
  } finally {
    if (current === requestId) {
      loading.value = false
      stopTimer()
    }
  }
}

/* ---------- показ результата ---------- */
const dayNumbers = computed(() => {
  if (!result.value) return []
  return [...new Set(result.value.map((m) => Number(m.day_number)))].sort((a, b) => a - b)
})

const typeKey = (m) => String(m.meal_type || '').toLowerCase().trim()
const typeLabel = (m) => {
  const t = String(m.meal_type || '').trim()
  return t ? t.charAt(0).toUpperCase() + t.slice(1) : ''
}

// Порядок в течение дня: завтрак, (перекус), обед, перекус, ужин, (перекус)
const dayMeals = computed(() => {
  if (!result.value) return []
  const list = result.value.filter((m) => Number(m.day_number) === activeDay.value)
  const by = { завтрак: [], обед: [], ужин: [], перекус: [] }
  const other = []
  for (const m of list) {
    const t = typeKey(m)
    ;(Object.hasOwn(by, t) ? by[t] : other).push(m)
  }
  const s = by.перекус
  const n = s.length
  const out = [...by.завтрак]
  if (n >= 2) out.push(s[0])
  out.push(...by.обед)
  if (n >= 1) out.push(s[n >= 2 ? 1 : 0])
  out.push(...by.ужин)
  if (n >= 3) out.push(...s.slice(2))
  return [...out, ...other]
})
</script>

<template>
  <div class="diet-bg">
    <main class="diet-page">
      <!-- Левая колонка: параметры (без рамки, прямо на кремовом фоне) -->
      <section class="params" aria-label="Параметры рациона">
        <h1>Рацион с ИИ</h1>
        <p class="lead">Выберите параметры, и наш ИИ-помощник составит меню на каждый день!</p>

        <p v-if="refsLoading" class="params-state">Загружаем кухни и аллергены…</p>

        <div v-else-if="refsError" class="params-state">
          <p class="params-error">{{ refsError }}</p>
          <button class="btn btn-neutral" type="button" @click="loadRefs">Повторить</button>
        </div>

        <form v-else class="form" novalidate @submit.prevent="generate">
          <!-- Кухня -->
          <div class="field">
            <label for="d-cuisine">Предпочитаемая кухня</label>
            <select
              id="d-cuisine"
              v-model="cuisineId"
              :class="{ invalid: cuisineError }"
              @change="cuisineError = ''"
            >
              <option value="" disabled>Выберите кухню</option>
              <option v-for="c in cuisines" :key="c.id" :value="c.id">{{ c.name }}</option>
            </select>
            <p v-if="cuisines.length === 0" class="hint">Справочник кухонь пока пуст. Кухни добавляет администратор.</p>
            <p v-if="cuisineError" class="field-error">{{ cuisineError }}</p>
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

          <!-- Количество дней -->
          <div class="field">
            <label for="d-days">
              Количество дней:
              <strong>{{ days }} {{ daysWord(days) }}</strong>
            </label>
            <StepSlider id="d-days" v-model="days" :min="1" :max="14" label="Количество дней" />
          </div>

          <!-- Приёмы пищи -->
          <fieldset class="field meals">
            <legend class="label">Какие приёмы пищи включить в план</legend>
            <div v-for="opt in MEAL_OPTIONS" :key="opt.key" class="meal-row">
              <label class="check">
                <input v-model="meals[opt.key]" type="checkbox" @change="mealsError = ''" />
                <span class="box">
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
                </span>
                {{ opt.label }}
              </label>

              <div v-if="opt.key === 'snacks' && meals.snacks" class="snack-range">
                <div class="snack-slider">
                  <StepSlider v-model="snacksPerDay" :min="1" :max="3" label="Сколько перекусов в день" />
                </div>
                <span class="snack-unit">в день</span>
              </div>
            </div>
            <p v-if="mealsError" class="field-error">{{ mealsError }}</p>
          </fieldset>

          <!-- Комментарий -->
          <div class="field">
            <label for="d-comment">Пожелания <span class="label-hint">(необязательно)</span></label>
            <textarea
              id="d-comment"
              v-model="comment"
              rows="5"
              :maxlength="MAX_COMMENT"
              placeholder="Например: больше овощей, простые блюда"
            ></textarea>
            <p class="counter">{{ comment.length }} / {{ MAX_COMMENT }}</p>
          </div>

          <button class="btn btn-accent submit" type="submit" :disabled="loading">
            {{ loading ? 'Составляем…' : 'Составить рацион' }}
          </button>
        </form>
      </section>

      <!-- Правая колонка: результат -->
      <section class="result" aria-live="polite" aria-label="Рацион">
        <div v-if="loading" class="r-state">
          <div class="spinner" aria-hidden="true"></div>
          <p class="r-title">Составляем рацион…</p>
          <p>Это может занять до минуты. Прошло: {{ elapsed }} с</p>
        </div>

        <div v-else-if="error" class="r-state r-error">
          <p class="r-title">Не получилось :(</p>
          <p>{{ error }}</p>
          <button class="btn btn-neutral" type="button" @click="generate">Попробовать снова</button>
        </div>

        <div v-else-if="result" class="plan">
          <h2>Ваш рацион</h2>

          <div class="tabs" role="tablist" aria-label="Дни">
            <button
              v-for="d in dayNumbers"
              :key="d"
              class="tab"
              :class="{ on: d === activeDay }"
              type="button"
              role="tab"
              :aria-selected="d === activeDay"
              @click="activeDay = d"
            >
              День {{ d }}
            </button>
          </div>

          <div class="meals-list">
            <article v-for="(m, i) in dayMeals" :key="i" class="meal">
              <h3>{{ m.name }}</h3>
              <p v-if="typeLabel(m)" class="meal-type">{{ typeLabel(m) }}</p>
              <p v-if="m.description" class="meal-desc">{{ m.description }}</p>
            </article>
          </div>

          <p class="note">
            ИИ не гарантирует безопасность при аллергии. Перед приготовлением проверяйте состав продуктов и риск перекрёстного загрязнения.
          </p>
        </div>

        <div v-else class="r-state r-empty">
          <p class="r-title">Здесь появится ваш рацион</p>
          <p>Заполните параметры слева и нажмите «Составить рацион».</p>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
/* Кремовая полоса во всю ширину; её верх уходит под скруглённые углы шапки */
.diet-bg {
  position: relative;
  min-height: calc(100vh - 6rem);
}
.diet-bg::before {
  content: '';
  position: absolute;
  top: -40px;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--cream);
  z-index: -1;
}

.diet-page {
  max-width: var(--page-max);
  margin: 0 auto;
  padding: 2rem 2rem 3rem;
  display: flex;
  flex-wrap: wrap;
  gap: 2rem;
  align-items: flex-start;
}

/* ---------- левая колонка ---------- */
.params { flex: 0 1 26rem; min-width: 0; }
.params h1 { font-size: 2.3rem; }
.lead { margin: 0.5rem 0 1.75rem; font-size: 1.05rem; }
.params-state { font-size: 1.05rem; }
.params-state .btn { margin-top: 1rem; }
.params-error { color: var(--red-dark); font-weight: 600; }

.form { display: flex; flex-direction: column; gap: 1.6rem; }

.field { display: flex; flex-direction: column; gap: 0.5rem; min-width: 0; border: none; }
/* Только подписи самих полей (капсулы и галочки сюда не попадают) */
.field > label,
.label { font-size: 1.05rem; font-weight: 600; }
.label-hint { opacity: 0.7; font-size: 0.95rem; font-weight: 500; }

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
.field textarea:focus,
.field select:focus { border-color: var(--orange); }
.field .invalid { border-color: var(--red-dark); }

.field select {
  appearance: none;
  -webkit-appearance: none;
  cursor: pointer;
  padding-right: 2.5rem;
  background: var(--offwhite) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8' fill='none' stroke='%23401f1a' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M1 1.5l5 5 5-5'/%3E%3C/svg%3E") no-repeat right 1.1rem center;
}

/* Аллергены */
.pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  max-height: 8.3rem;          /* примерно 3 ряда капсул, дальше скролл */
  overflow-y: auto;
  padding: 3px 0.5rem 3px 3px; /* запас, чтобы рамка и обводка фокуса не обрезались, и чтобы скролл не налезал на капсулы */
  scrollbar-width: thin;
  scrollbar-color: var(--caramel-dark) transparent;
}
.pill {
  position: relative;
  display: inline-flex;
  align-items: center;
  padding: 0.35rem 1.1rem;
  border: 2px solid var(--caramel-dark);
  border-radius: var(--radius-btn);
  color: var(--text);
  font-weight: 600;
  font-size: 0.95rem;
  cursor: pointer;
  user-select: none;
  transition: background 0.15s ease, color 0.15s ease;
}
.pill:hover { background: rgba(156, 85, 66, 0.3); }
.pill.on { background: var(--caramel-dark); color: var(--offwhite); }
.pill input { position: absolute; opacity: 0; pointer-events: none; }
.pill:has(input:focus-visible) { outline: 2px solid var(--text); outline-offset: 2px; }

/* Приёмы пищи */
.meals { gap: 0.4rem; }
.meals legend { margin-bottom: 0.4rem; }
.meal-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.25rem 1.25rem;
  min-height: 3.0rem;
}
.check {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 0.75rem;
  font-size: 1.05rem;
  font-weight: 500;
  cursor: pointer;
  user-select: none;
}
.check input { position: absolute; opacity: 0; pointer-events: none; }
.box {
  width: 1.7rem;
  height: 1.7rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 2px solid var(--caramel-dark);
  border-radius: 8px;
  background: var(--offwhite);
  color: var(--offwhite);
  transition: background 0.15s ease;
}
.box .icon { width: 1.1rem; height: 1.1rem; stroke-width: 2.6; opacity: 0; }
.check input:checked + .box { background: var(--caramel-dark); }
.check input:checked + .box .icon { opacity: 1; }
.check input:focus-visible + .box { outline: 2px solid var(--caramel-dark); outline-offset: 2px; }

/* Слайдер перекусов справа от «Перекусы» */
.snack-range { display: flex; align-items: flex-start; gap: 0.75rem; }
.snack-slider { width: 9rem; }
.snack-unit { font-weight: 600; padding-top: 0.35rem; white-space: nowrap; }

.hint { font-size: 0.95rem; opacity: 0.8; }
.field-error { color: var(--red-dark); font-size: 0.95rem; font-weight: 700; }
.counter { text-align: right; font-size: 0.9rem; opacity: 0.7; }

/* Кнопка на всю ширину колонки */
.submit { width: 100%; }

/* ---------- правая колонка (как страница рецепта) ---------- */
.result {
  flex: 1 1 30rem;
  min-width: 0;
  background: var(--beige);
  border-radius: var(--radius-block);
  padding: 2.25rem 2.5rem 2.5rem;
  min-height: 24rem;
}

.r-state {
  min-height: 18rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  text-align: center;
  font-size: 1.05rem;
}
.r-title { font-family: var(--font-head); font-weight: 700; font-size: 1.5rem; }
.r-error .r-title,
.r-error p:not(.r-title) { color: var(--red-dark); }
.r-error p:not(.r-title) { font-weight: 600; max-width: 28rem; }
.r-state .btn { margin-top: 0.5rem; }
.r-empty { opacity: 0.8; }

.spinner {
  width: 3rem;
  height: 3rem;
  border: 4px solid rgba(64, 31, 26, 0.2);
  border-top-color: var(--caramel-dark);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

.plan { display: flex; flex-direction: column; gap: 1.5rem; }
.plan h2 { font-size: 2.3rem; }

/* Вкладки-дни */
.tabs { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.tab {
  padding: 0.4rem 1.2rem;
  border: 2px solid var(--caramel-dark);
  border-radius: var(--radius-btn);
  background: transparent;
  color: var(--caramel-dark);
  font-size: 1rem;
  font-weight: 700;
  cursor: pointer;
  transition: background 0.15s ease;
}
.tab:hover { background: rgba(156, 85, 66, 0.15); }
.tab.on { background: var(--caramel-dark); color: var(--offwhite); }

/* Мини-карточки приёмов пищи */
.meals-list { display: flex; flex-direction: column; gap: 1.25rem; }
.meal {
  background: var(--offwhite);
  border-radius: var(--radius-card);
  padding: 1.4rem 1.75rem 1.6rem;
}
.meal h3 { font-size: 1.4rem; overflow-wrap: anywhere; }
.meal-type {
  display: inline-block;
  margin-top: 0.6rem;
  padding: 0.1rem 0.95rem;
  border: 2px solid var(--caramel-dark);
  border-radius: var(--radius-btn);
  color: var(--caramel-dark);
  font-weight: 700;
  font-size: 0.95rem;
}
.meal-desc {
  margin-top: 0.9rem;
  font-size: 1.1rem;
  line-height: 1.8;
  white-space: pre-line;
  overflow-wrap: anywhere;
}

.note {
  padding: 1rem 1.4rem;
  background: var(--cream);
  border-radius: var(--radius-card);
  font-size: 0.95rem;
}
</style>