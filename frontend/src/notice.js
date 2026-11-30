import { reactive } from 'vue'

export const notice = reactive({ text: '' })

let timer = null

export function showNotice(text, ms = 4500) {
  notice.text = text
  clearTimeout(timer)
  timer = setTimeout(() => {
    notice.text = ''
  }, ms)
}

export function hideNotice() {
  clearTimeout(timer)
  notice.text = ''
}