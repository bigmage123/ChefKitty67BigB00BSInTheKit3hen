<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: Number, required: true },
  min: { type: Number, default: 1 },
  max: { type: Number, required: true },
  id: { type: String, default: undefined },
  label: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue'])

const values = computed(() =>
  Array.from({ length: props.max - props.min + 1 }, (_, i) => props.min + i),
)
// Много значений — кружки делаем чуть меньше, чтобы все поместились
const compact = computed(() => props.max - props.min > 5)

// Доля от 0 до 1: где на линии стоит значение v
const share = (v) => (v - props.min) / (props.max - props.min)
// Центр кружка: отступ 1rem (половина невидимого ползунка) + доля от оставшейся ширины
const pos = (v) => `calc(1rem + (100% - 2rem) * ${share(v)})`

function onInput(e) {
  emit('update:modelValue', Number(e.target.value))
}
</script>

<template>
  <div class="ss" :class="{ compact }">
    <div class="ss-track">
      <div class="ss-fill" :style="{ width: share(modelValue) * 100 + '%' }"></div>
    </div>

    <span v-for="v in values" :key="v" class="ss-stop" :style="{ left: pos(v) }">
      <span class="ss-dot" :class="{ done: v < modelValue }"></span>
      <span class="ss-label" :class="{ on: v === modelValue }">{{ v }}</span>
    </span>

    <span class="ss-thumb" :style="{ left: pos(modelValue) }"></span>

    <!-- Настоящий ползунок лежит сверху невидимым: он даёт перетаскивание и управление стрелками -->
    <input
      :id="id"
      class="ss-input"
      type="range"
      :min="min"
      :max="max"
      step="1"
      :value="modelValue"
      :aria-label="label || undefined"
      @input="onInput"
    />
  </div>
</template>

<style scoped>
.ss {
  position: relative;
  width: 100%;
  height: 3.4rem;
}

/* Линия */
.ss-track {
  position: absolute;
  left: 1rem;
  right: 1rem;
  top: 1rem;
  height: 6px;
  transform: translateY(-50%);
  border-radius: 6px;
  background: rgba(156, 85, 66, 0.3);
}
.ss-fill {
  height: 100%;
  border-radius: 6px;
  background: var(--caramel-dark);
}

/* Кружки со значениями снизу */
.ss-stop {
  position: absolute;
  top: 0;
  transform: translateX(-50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  pointer-events: none;
}
/* Ещё не пройденный: пустой, с лёгким контуром цвета линии */
.ss-dot {
  width: 1.3rem;
  height: 1.3rem;
  margin-top: 0.35rem;
  border: 2px solid rgba(156, 85, 66, 0.3);
  border-radius: 50%;
  background: var(--offwhite);
}
/* Пройденный (левее выбранного): залит карамельным, без контура */
.ss-dot.done {
  border-color: transparent;
  background: var(--caramel-dark);
}
.ss-label {
  margin-top: 0.45rem;
  font-size: 0.9rem;
  font-weight: 600;
  line-height: 1;
  opacity: 0.75;
}
.ss-label.on { opacity: 1; font-weight: 800; }

.compact .ss-dot { width: 1.1rem; height: 1.1rem; margin-top: 0.45rem; }
.compact .ss-label { font-size: 0.78rem; }

/* Выбранное значение: тот же цвет, без контура, чуть крупнее остальных */
.ss-thumb {
  position: absolute;
  top: 1rem;
  width: 1.7rem;
  height: 1.7rem;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  background: var(--caramel-dark);
  pointer-events: none;
  transition: left 0.1s ease;
}
.compact .ss-thumb { width: 1.45rem; height: 1.45rem; }
.ss:has(.ss-input:focus-visible) .ss-thumb { outline: 2px solid var(--text); outline-offset: 3px; }

/* Невидимый настоящий ползунок (его размер задаёт, как далеко ходит кружок) */
.ss-input {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  height: 2rem;
  margin: 0;
  opacity: 0;
  cursor: pointer;
  -webkit-appearance: none;
  appearance: none;
  background: transparent;
}
.ss-input::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 2rem;
  height: 2rem;
}
.ss-input::-moz-range-thumb {
  width: 2rem;
  height: 2rem;
  border: none;
}
</style>