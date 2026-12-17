import { ref, watch } from 'vue'
import '@/css/big-task03.scss'

const saved = localStorage.getItem('shiguang-theme')
export const themePreference = ref(['light', 'dark', 'system'].includes(saved) ? saved : 'system')

watch(
  themePreference,
  (theme) => {
    document.documentElement.dataset.sgPreference = theme
    localStorage.setItem('shiguang-theme', theme)
  },
  { immediate: true },
)
