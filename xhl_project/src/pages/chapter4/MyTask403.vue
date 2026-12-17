<script setup lang="js">
import { ref, watch } from 'vue'
import { useQuasar } from 'quasar'
import MyLogin403 from '@/components/chapter4/MyLogin403.vue'
import {
  apiDeleteItem,
  apiGetMine,
  apiGetMyItems,
  apiPostItem,
  errorRef,
  isLoadingRef,
} from '@/components/apis/webApi'

const $q = useQuasar()
const ack = ref(null)
const itemId = ref(0)

watch(isLoadingRef, (loading) => {
  if (loading) $q.loading.show()
  else $q.loading.hide()
})

watch(errorRef, (error) => {
  if (error) {
    $q.notify({ type: 'negative', message: error.message })
  }
})

async function runRequest(request) {
  try {
    ack.value = await request()
  } catch (error) {
    ack.value = errorRef.value ?? error.message
  }
}

function getMine() {
  return runRequest(apiGetMine)
}

function getMyItems() {
  return runRequest(apiGetMyItems)
}

async function postItem() {
  await runRequest(() =>
    apiPostItem({
      title: `title at ${new Date().toISOString()}`,
      description: 'Task403 test item',
      content: `content at ${new Date().toISOString()}`,
      type: 1,
    }),
  )
  const createdId = ack.value?.data?.id ?? ack.value?.id
  if (createdId != null) itemId.value = createdId
}

function deleteItem() {
  return runRequest(() => apiDeleteItem(itemId.value))
}
</script>

<template>
  <div>
    <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
    <div class="column q-pa-sm q-gutter-sm" style="max-width: 800px">
      <MyLogin403 />
      <div class="row q-gutter-sm">
        <q-btn color="primary" label="Get Mine" dense outline no-caps @click="getMine" />
        <q-btn color="accent" label="Get My Items" dense outline no-caps @click="getMyItems" />
        <q-btn color="secondary" label="Post Item" dense outline no-caps @click="postItem" />
        <q-btn color="negative" label="Delete Item" dense outline no-caps :disable="!(itemId > 0)" @click="deleteItem" />
      </div>
      <q-input v-model.number="itemId" label="Item Id" type="number" dense />
      <p class="preserve-format">isLoadingRef:{{ isLoadingRef }}</p>
      <p v-if="errorRef" class="preserve-format">
        errorRef: {{ JSON.stringify(errorRef, null, 2) }}
      </p>
      <p v-if="ack !== null" class="preserve-format">ack: {{ JSON.stringify(ack, null, 2) }}</p>
    </div>
  </div>
</template>

<style scoped>
.preserve-format {
  white-space: pre-wrap;
  word-break: break-all;
  tab-size: 2;
  padding: 5px;
  border: 1px solid #ccc;
}
</style>
