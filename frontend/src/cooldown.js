import { ref, onUnmounted } from 'vue'

export function useCooldown(seconds = 60) {
  const left = ref(0)
  let timer = null

  function start() {
    left.value = seconds
    clearInterval(timer)
    timer = setInterval(() => {
      left.value -= 1
      if (left.value <= 0) {
        left.value = 0
        clearInterval(timer)
        timer = null
      }
    }, 1000)
  }

  // Когда страницу закрыли, таймер останавливаем
  onUnmounted(() => clearInterval(timer))

  return { left, start }
}