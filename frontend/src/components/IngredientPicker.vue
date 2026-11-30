<script setup>
import { ref, computed, nextTick, onMounted, onUnmounted } from 'vue'
import { api, ApiError } from '../api'

const props = defineProps({
  // Ингредиенты рецепта: [{ ingredient_id, name, quantity, measurement }]
  modelValue: { type: Array, required: true },
  // Весь справочник ингредиентов: [{ id, name }]
  ingredients: { type: Array, required: true },
  // Сообщение об ошибке от формы (например, «Добавьте хотя бы один ингредиент»)
  error: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue', 'update-ingredients', 'clear-error'])

const UNITS = [
  { value: 1, label: 'граммы' },
  { value: 2, label: 'штуки' },
  { value: 3, label: 'миллилитры' },
]
const UNIT_SHORT = { 1: 'г', 2: 'шт.', 3: 'мл' }

/* Единый вид для сравнения: без пробелов по краям, без учёта регистра, ё = е */
const norm = (s) => s.trim().toLowerCase().replaceAll('ё', 'е')

const query = ref('')
const listOpen = ref(false)
const pending = ref(null) // выбранный, но ещё не добавленный в рецепт ингредиент { id, name }
const quantity = ref('')
const measurement = ref(1)
const quantityError = ref('')
const message = ref('')
const creating = ref(false)
const searchInput = ref(null)
const qtyInput = ref(null)

// Форма использует это, чтобы понять: есть ли «недоделанный» ингредиент
const hasPending = computed(() => pending.value !== null)
defineExpose({ hasPending })

/* ---------- подсказки ---------- */
const trimmed = computed(() => query.value.trim())
const taken = computed(() => new Set(props.modelValue.map((i) => i.ingredient_id)))

const suggestions = computed(() => {
  const q = norm(query.value)
  if (!q) return []
  return props.ingredients
    .filter((i) => !taken.value.has(i.id) && norm(i.name).includes(q))
    .sort((a, b) => Number(!norm(a.name).startsWith(q)) - Number(!norm(b.name).startsWith(q)))
    .slice(0, 6)
})

const exactMatch = computed(() => {
  const q = norm(query.value)
  if (!q) return null
  return props.ingredients.find((i) => norm(i.name) === q) || null
})

const alreadyInRecipe = computed(() => !!exactMatch.value && taken.value.has(exactMatch.value.id))
const canCreate = computed(() => trimmed.value !== '' && !exactMatch.value)
const showList = computed(() => listOpen.value && trimmed.value !== '')

function onInput() {
  listOpen.value = true
  message.value = ''
}

/* ---------- выбор ингредиента ---------- */
async function pick(ing) {
  pending.value = { id: ing.id, name: ing.name }
  query.value = ''
  listOpen.value = false
  quantity.value = ''
  measurement.value = 1
  quantityError.value = ''
  emit('clear-error')
  await nextTick()
  qtyInput.value?.focus()
}

async function cancelPending() {
  pending.value = null
  quantityError.value = ''
  await nextTick()
  searchInput.value?.focus()
}

/* ---------- создание нового ингредиента в справочнике ---------- */
async function createNew() {
  const name = trimmed.value
  if (!name || creating.value) return
  creating.value = true
  message.value = ''
  try {
    const created = await api('/ingredients/', { method: 'POST', body: { name } })
    emit('update-ingredients', [...props.ingredients, created])
    await pick(created)
  } catch (e) {
    if (e instanceof ApiError && (e.status === 400 || e.status === 409)) {
      // Бэкенд говорит, что такой уже есть: обновляем справочник и выбираем существующий
      try {
        const all = await api('/ingredients/', { params: { skip: 0, limit: 1000 } })
        emit('update-ingredients', all)
        const found = all.find((i) => norm(i.name) === norm(name))
        if (found) {
          await pick(found)
          message.value = 'Такой ингредиент уже есть в справочнике, мы выбрали его.'
          return
        }
      } catch {
        /* упадём в общее сообщение ниже */
      }
      message.value = 'Не удалось добавить ингредиент. Попробуйте ещё раз.'
    } else if (e instanceof ApiError && e.status === 403) {
      message.value = 'Недостаточно прав для добавления ингредиента.'
    } else if (!(e instanceof ApiError && e.status === 401)) {
      message.value = 'Не удалось добавить ингредиент. Проверьте соединение и попробуйте ещё раз.'
    }
  } finally {
    creating.value = false
  }
}

function onEnter() {
  if (!trimmed.value) return
  if (exactMatch.value) {
    if (!alreadyInRecipe.value) pick(exactMatch.value)
    return
  }
  if (suggestions.value[0]) {
    pick(suggestions.value[0])
    return
  }
  createNew()
}

/* ---------- добавление в рецепт и удаление ---------- */
async function addToRecipe() {
  const q = Number(String(quantity.value).replace(',', '.'))
  if (!String(quantity.value).trim() || !(q > 0)) {
    quantityError.value = 'Укажите количество больше нуля'
    return
  }
  emit('update:modelValue', [
    ...props.modelValue,
    {
      ingredient_id: pending.value.id,
      name: pending.value.name,
      quantity: q,
      measurement: Number(measurement.value),
    },
  ])
  pending.value = null
  quantity.value = ''
  measurement.value = 1
  quantityError.value = ''
  message.value = ''
  await nextTick()
  searchInput.value?.focus()
}

function remove(id) {
  emit('update:modelValue', props.modelValue.filter((i) => i.ingredient_id !== id))
}

const fmt = (q) => Number(q).toLocaleString('ru-RU')

/* ---------- закрытие подсказок по клику в стороне ---------- */
function onDocumentClick(e) {
  if (!e.target.closest('.ing-picker')) listOpen.value = false
}
onMounted(() => document.addEventListener('click', onDocumentClick))
onUnmounted(() => document.removeEventListener('click', onDocumentClick))
</script>

<template>
  <div class="ing-picker">
    <!-- Шаг 1: поиск по справочнику -->
    <div v-if="!pending" class="search">
      <div class="search-field">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></svg>
        <input
          ref="searchInput"
          v-model="query"
          type="text"
          placeholder="Начните вводить название ингредиента"
          aria-label="Название ингредиента"
          autocomplete="off"
          @input="onInput"
          @focus="listOpen = true"
          @keydown.enter.prevent="onEnter"
          @keydown.esc="listOpen = false"
        />
      </div>

      <ul v-if="showList" class="drop">
        <li v-for="ing in suggestions" :key="ing.id">
          <button type="button" @click="pick(ing)">{{ ing.name }}</button>
        </li>
        <li v-if="alreadyInRecipe" class="drop-note">Этот ингредиент уже добавлен в рецепт</li>
        <li v-else-if="suggestions.length === 0" class="drop-note">Такого ингредиента нет в справочнике</li>
        <li v-if="canCreate">
          <button type="button" class="drop-new" :disabled="creating" @click="createNew">
            <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 8v8M8 12h8" /></svg>
            {{ creating ? 'Добавляем…' : `Добавить новый ингредиент «${trimmed}»` }}
          </button>
        </li>
      </ul>
    </div>

    <!-- Шаг 2: количество и единица для выбранного ингредиента -->
    <div v-else class="pending">
      <div class="pending-name">
        <span>{{ pending.name }}</span>
        <button type="button" aria-label="Выбрать другой ингредиент" @click="cancelPending">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
        </button>
      </div>
      <div class="pending-row">
        <div class="pending-field">
          <label for="ing-qty">Количество</label>
          <input
            id="ing-qty"
            ref="qtyInput"
            v-model="quantity"
            type="number"
            min="0"
            step="any"
            :class="{ invalid: quantityError }"
            @input="quantityError = ''"
            @keydown.enter.prevent="addToRecipe"
          />
        </div>
        <div class="pending-field">
          <label for="ing-unit">Единица</label>
          <select id="ing-unit" v-model="measurement">
            <option v-for="u in UNITS" :key="u.value" :value="u.value">{{ u.label }}</option>
          </select>
        </div>
        <button class="btn btn-neutral add-btn" type="button" @click="addToRecipe">Добавить</button>
      </div>
      <p v-if="quantityError" class="field-error">{{ quantityError }}</p>
    </div>

    <p v-if="message" class="note">{{ message }}</p>
    <p v-if="error" class="field-error">{{ error }}</p>

    <!-- Уже добавленные в рецепт -->
    <ul v-if="modelValue.length" class="added">
      <li v-for="item in modelValue" :key="item.ingredient_id">
        <span class="a-name">{{ item.name }}</span>
        <span class="a-qty">{{ fmt(item.quantity) }} {{ UNIT_SHORT[item.measurement] }}</span>
        <button type="button" class="a-remove" :aria-label="`Удалить ингредиент ${item.name}`" @click="remove(item.ingredient_id)">
          Удалить
        </button>
      </li>
    </ul>
    <p v-else class="hint">Ингредиенты пока не добавлены</p>
  </div>
</template>

<style scoped>
.ing-picker { display: flex; flex-direction: column; gap: 0.75rem; }

.search { position: relative; }
.search-field {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  background: var(--offwhite);
  color: var(--text);
  border: 2px solid transparent;
  border-radius: var(--radius-btn);
  padding: 0 1.1rem;
}
.search-field:focus-within { border-color: var(--orange); }
.search-field input {
  width: 100%;
  border: none;
  outline: none;
  background: transparent;
  color: var(--text);
  font-size: 1rem;
  padding: 0.7rem 0;
}

/* Выпадающий список */
.drop {
  position: absolute;
  top: calc(100% + 0.4rem);
  left: 0;
  right: 0;
  z-index: 5;
  list-style: none;
  background: var(--offwhite);
  color: var(--text);
  border: 2px solid var(--green-light);
  border-radius: var(--radius-card);
  box-shadow: 0 0.5rem 1rem rgba(64, 31, 26, 0.3);
  padding: 0.35rem;
  max-height: 16rem;
  overflow-y: auto;
}
.drop button {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  width: 100%;
  text-align: left;
  background: none;
  border: none;
  cursor: pointer;
  padding: 0.5rem 0.8rem;
  border-radius: 12px;
  font-size: 0.95rem;
  color: var(--text);
}
.drop button:hover,
.drop button:focus-visible { background: var(--cream); }
.drop button:disabled { opacity: 0.6; cursor: wait; }
.drop-note { padding: 0.5rem 0.8rem; font-size: 0.9rem; opacity: 0.75; }
.drop-new { font-weight: 700; color: var(--caramel-dark); }
.drop-new .icon { width: 1.1rem; height: 1.1rem; }

/* Выбранный ингредиент: количество и единица */
.pending {
  background: rgba(252, 251, 247, 0.1);
  border-radius: var(--radius-card);
  padding: 1rem 1.25rem 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}
.pending-name {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  font-family: var(--font-head);
  font-weight: 700;
  font-size: 1.25rem;
  overflow-wrap: anywhere;
}
.pending-name button {
  width: 2rem;
  height: 2rem;
  flex-shrink: 0;
  border: none;
  border-radius: 50%;
  background: none;
  color: var(--offwhite);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.pending-name button:hover { background: rgba(252, 251, 247, 0.2); }
.pending-name .icon { width: 1.1rem; height: 1.1rem; stroke-width: 2.2; }

.pending-row { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 0.75rem; }
.pending-field { display: flex; flex-direction: column; gap: 0.3rem; }
.pending-field label { font-size: 0.95rem; }
.pending-field input,
.pending-field select {
  padding: 0.6rem 1rem;
  border: 2px solid transparent;
  border-radius: var(--radius-card);
  background: var(--offwhite);
  color: var(--text);
  font-size: 1rem;
  outline: none;
}
.pending-field input { width: 9rem; }
.pending-field input:focus,
.pending-field select:focus { border-color: var(--orange); }
.pending-field input.invalid { border-color: #ffb59e; }
.add-btn { padding: 0.7rem 1.75rem; }

/* Список добавленных */
.added { list-style: none; display: flex; flex-direction: column; gap: 0.5rem; }
.added li {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.6rem 0.75rem 0.6rem 1.25rem;
  background: var(--brown-neutral);
  border-radius: var(--radius-card);
}
.a-name { flex: 1; overflow-wrap: anywhere; }
.a-qty { font-weight: 700; white-space: nowrap; }
.a-remove {
  background: none;
  border: none;
  cursor: pointer;
  color: var(--offwhite);
  font-size: 0.95rem;
  font-weight: 600;
  text-decoration: underline;
  padding: 0.3rem 0.6rem;
  border-radius: var(--radius-btn);
}
.a-remove:hover { background: rgba(252, 251, 247, 0.15); }

.hint { font-size: 0.95rem; opacity: 0.75; }
.note { font-size: 0.95rem; color: var(--cream); }
.field-error { color: #ffb59e; font-size: 0.95rem; font-weight: 600; }
</style>