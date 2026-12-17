<script setup>
import { onActivated, ref, watch } from 'vue'
import { useQuasar } from 'quasar'
import { apiGetMine, apiUpdateMine, apiUploadImage, apiGetData } from '@/components/apis/webApi'
import { useAuthStore } from '@/stores/authStore'
const emit = defineEmits(['open-item'])
const $q = useQuasar()
const auth = useAuthStore()
const name = ref(auth.name)
const saving = ref(false)
const error = ref('')
const myComments = ref([])
watch(
  () => auth.name,
  (value) => {
    name.value = value
  },
)
async function refresh() {
  if (!auth.isLogin) return
  try {
    await apiGetMine()
    myComments.value = await apiGetData('/comments/mine/')
    name.value = auth.name
    error.value = ''
  } catch (e) {
    error.value = e.message
  }
}
onActivated(refresh)
async function save() {
  if (saving.value) return
  saving.value = true
  try {
    await apiUpdateMine({ name: name.value.trim(), avatar: auth.avatar || '' })
    await apiGetMine()
    $q.notify({ type: 'positive', message: '资料已保存' })
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  } finally {
    saving.value = false
  }
}
async function upload(event) {
  const file = event.target.files?.[0]
  if (!file || saving.value) return
  if (
    !['image/jpeg', 'image/png', 'image/webp', 'image/gif'].includes(file.type) ||
    file.size > 5 * 1024 * 1024
  ) {
    $q.notify({ type: 'negative', message: '请选择 5 MB 以内的 JPEG、PNG、WebP 或 GIF 图片' })
    event.target.value = ''
    return
  }
  saving.value = true
  try {
    const src = await apiUploadImage(file)
    await apiUpdateMine({ name: auth.name, avatar: src })
    await apiGetMine()
    $q.notify({ type: 'positive', message: '头像已更新' })
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  } finally {
    saving.value = false
    event.target.value = ''
  }
}
</script>
<template>
  <div class="sg-profile">
    <q-banner v-if="!auth.isLogin" class="sg-note"
      >请先登录以查看个人资料。<q-btn
        flat
        color="primary"
        label="去登录"
        to="/login-page" /></q-banner
    ><q-card v-else style="max-width: 640px; margin: auto"
      ><q-form aria-label="个人资料" @submit.prevent="save"
        ><q-card-section class="column items-center q-gutter-md"
          ><q-banner v-if="error" class="sg-error" role="alert"
            >{{ error }}<q-btn flat label="重试" @click="refresh" /></q-banner
          ><q-avatar size="90px" color="grey-2"
            ><q-img
              v-if="auth.avatar"
              :src="auth.getFullUrlPath(auth.avatar)"
              alt="用户头像"
            /><span v-else>{{ (auth.name || '?')[0] }}</span></q-avatar
          ><label
            >更换头像（最大 5 MB）<input
              type="file"
              accept="image/jpeg,image/png,image/webp,image/gif"
              :disabled="saving"
              @change="upload" /></label
          ><q-input
            v-model="name"
            label="昵称（2–30 个字符）"
            name="name"
            maxlength="30"
            :rules="[(v) => v.trim().length >= 2 || '昵称至少 2 个字符']"
            lazy-rules
            class="full-width"
            :disable="saving" />
          <div>{{ auth.email }}</div>
          <div class="text-caption" style="overflow-wrap: anywhere; max-width: 100%">
            用户编号：{{ auth.uuid }}
          </div>
          <div class="sg-meta">
            发布 {{ auth.item_count }} 条 · 留言 {{ auth.comment_count }} 条
          </div>
          <q-separator class="full-width" />
          <div class="text-h6 self-start">我的留言</div>
          <p v-if="!myComments.length" class="sg-meta self-start">暂无留言</p>
          <q-card v-for="comment in myComments" :key="comment.id" flat bordered class="full-width"
            ><q-card-section
              >{{ comment.content }}
              <div class="text-caption">
                {{ comment.item?.title || '所属线索' }} ·
                {{ auth.getTimeStamp(comment.create_time) }}
              </div>
              <q-btn
                flat
                label="查看所属线索"
                @click="emit('open-item', { id: comment.item_id }, comment.id)" /></q-card-section
          ></q-card>
          <q-btn
            color="primary"
            type="submit"
            :loading="saving"
            label="保存资料" /></q-card-section></q-form
    ></q-card>
  </div>
</template>
