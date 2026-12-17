import { createPinia } from 'pinia'
import { useAuthStore } from '@/stores/authStore'
import piniaPluginPersistedstate from 'pinia-plugin-persistedstate'

export default ({ app }) => {
  const pinia = createPinia()
  pinia.use(piniaPluginPersistedstate)
  app.use(pinia)
  const auth = useAuthStore(pinia)
  auth.$persist() // 清除旧版本持久化数据中的明文密码。
}
