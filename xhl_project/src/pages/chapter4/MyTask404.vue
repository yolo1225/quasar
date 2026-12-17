<script setup lang="js">
import { computed, reactive, ref, useTemplateRef, watch } from 'vue'
import { useQuasar } from 'quasar'
import DOMPurify from 'dompurify'
import MyEditor from '@/components/chapter4/MyEditor404.vue'
import MyLogin from '@/components/chapter4/MyLogin403.vue'
import { apiPostItem, isLoadingRef, errorRef } from '@/components/apis/webApi'
import { useAuthStore } from '@/stores/authStore'

const $q = useQuasar()
const authStore = useAuthStore()
const formRef = useTemplateRef('formRef')
const itemData = reactive({ id: 0, title: '', content: '', type: 1 })
const ack = ref(null)
const submitting = ref(false)
const titleRule = [
  (value) => value.trim().length >= 3 || 'the title length must be at least 3 characters',
]
const previewContent = computed(() =>
  DOMPurify.sanitize(ack.value?.content ?? '', { USE_PROFILES: { html: true } }),
)

watch(isLoadingRef, (loading) => {
  if (loading) $q.loading.show()
  else $q.loading.hide()
})
watch(errorRef, (error) => {
  if (error) $q.notify({ type: 'negative', message: error.message })
})

async function postItem() {
  if (submitting.value || !(await formRef.value.validate())) return
  submitting.value = true
  try {
    const response = await apiPostItem(itemData)
    ack.value = response?.data ?? response
    itemData.id = ack.value?.id ?? 0
    $q.notify({ type: 'positive', message: 'Article saved' })
  } catch {
    // 请求错误由共享接口状态统一提示，保留当前草稿。
  } finally {
    submitting.value = false
  }
}

function resetPost() {
  Object.assign(itemData, { id: 0, title: '', content: '', type: 1 })
  ack.value = null
  formRef.value?.resetValidation()
}
</script>

<template>
  <div>
    <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
    <div class="q-pa-sm">
      <MyLogin />
      <q-btn color="primary" outline dense no-caps :disable="submitting" @click="resetPost">
        Reset to Post New Article
      </q-btn>
      <q-form
        ref="formRef"
        aria-label="Article editor"
        class="q-gutter-sm q-mt-sm"
        @submit.prevent="postItem"
      >
        <q-input
          v-model="itemData.title"
          name="title"
          label="Title"
          :rules="titleRule"
          lazy-rules="ondemand"
        />
        <q-input
          v-model.number="itemData.id"
          name="articleId"
          label="Article id"
          type="number"
          min="0"
          step="1"
          :rules="[
            (value) =>
              (Number.isInteger(value) && value >= 0) ||
              'Article id must be a non-negative integer',
          ]"
          lazy-rules="ondemand"
        />
        <MyEditor v-model="itemData.content" @on-save="postItem" />
        <q-btn color="primary" type="submit" dense no-caps :loading="submitting">Submit</q-btn>
      </q-form>
      <div v-if="ack" class="bg-amber-1 q-mt-md q-pa-sm">
        <q-banner class="bg-accent text-white" role="status">Preview the article</q-banner>
        <div class="text-bold q-my-md">{{ ack.title }}</div>
        <div class="row justify-end q-gutter-sm">
          <div>Article id: {{ ack.id ?? 0 }}</div>
          <div v-if="ack.modify_time">{{ authStore.getTimeStamp(ack.modify_time) }}</div>
          <div>By {{ ack.owner?.name ?? ack.owner_id }}</div>
        </div>
        <q-separator />
        <div class="article q-mt-sm" v-html="previewContent" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.article :deep(p) {
  line-height: 1.6 !important;
  text-align: justify !important;
  hyphens: auto;
  overflow-wrap: anywhere;
  margin: 0 0 8px !important;
  padding: 0 !important;
  text-indent: 1em !important;
}
.article :deep(.vsbcontent_img) {
  text-align: center !important;
  text-indent: 0 !important;
  margin: 15px 0 !important;
}
.article :deep(img) {
  max-width: 100%;
  height: auto;
  display: block;
  margin: 15px auto !important;
}
</style>
