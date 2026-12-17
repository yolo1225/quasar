<script setup>
import { ref } from 'vue'
import { apiPostData } from '@/components/apis/webApi'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const open = ref(false)
const target = ref(null)
const reason = ref(null)
const description = ref('')
const busy = ref(false)
const error = ref('')
const reasons = [
  { label: '垃圾信息或广告', value: 'spam' },
  { label: '泄露个人信息', value: 'privacy' },
  { label: '骚扰或不当内容', value: 'abuse' },
  { label: '其他', value: 'other' },
]

function show(type, id) {
  target.value = { target_type: type, target_id: id }
  reason.value = null
  description.value = ''
  error.value = ''
  open.value = true
}

async function submit() {
  if (busy.value || !reason.value) return
  busy.value = true
  error.value = ''
  try {
    const result = await apiPostData('/reports/', {
      ...target.value,
      reason: reason.value,
      description: description.value,
    })
    open.value = false
    $q.notify({ type: 'positive', message: `举报已受理，编号 ${result.id}` })
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

defineExpose({ show })
</script>

<template>
  <q-dialog v-model="open" :persistent="busy">
    <q-card class="sg-theme sg-dialog sg-panel">
      <q-form @submit.prevent="submit">
        <q-card-section
          ><h2 class="sg-title">
            举报{{ target?.target_type === 'item' ? '线索' : '留言' }}
          </h2></q-card-section
        >
        <q-card-section class="q-gutter-md">
          <q-select
            v-model="reason"
            :options="reasons"
            emit-value
            map-options
            outlined
            popup-content-class="sg-theme sg-menu"
            label="举报原因"
          />
          <q-input
            v-model="description"
            outlined
            type="textarea"
            label="补充说明（选填）"
            maxlength="1000"
            counter
          />
          <q-banner v-if="error" class="sg-error" role="alert">{{ error }}</q-banner>
        </q-card-section>
        <q-card-actions align="right">
          <q-btn flat label="取消" :disable="busy" v-close-popup />
          <q-btn
            color="primary"
            label="提交举报"
            type="submit"
            :disable="!reason"
            :loading="busy"
          />
        </q-card-actions>
      </q-form>
    </q-card>
  </q-dialog>
</template>
