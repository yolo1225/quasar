<script setup lang="js">
import { reactive, useTemplateRef, watch } from 'vue'

const raw = defineProps(['data', 'options'])
const item_raw = JSON.parse(JSON.stringify(raw.data))

const item = reactive(item_raw)

const okButton = useTemplateRef('ok-button')
const emit = defineEmits(['onSubmit'])

function commitEdit() {
  emit('onSubmit', item)
}

function clickOkButton() {

  if (okButton.value) {
    const event = new MouseEvent('click')
    okButton.value.$el.dispatchEvent(event)
  }
}

watch(
  () => item.name,
  () => {
    let idx = item.avatar.lastIndexOf('/')
    item.avatar = item.avatar.slice(0, idx + 1) + item.name
  },
)
</script>

<template>
  <q-card style="max-width: 400px; min-width: 300px">
    <q-card-section>
      <div class="text-h6">Edit data</div>
    </q-card-section>
    <q-card-section>
      <q-item>
        <q-item-section avatar>
          <q-avatar>
            <q-img :src="item.avatar" />
          </q-avatar>
        </q-item-section>
        <q-item-section>
          <q-select
            v-model="item.name"
            :options="raw.options"
            behavior="menu"
            label="Choose Avatar"
          />
        </q-item-section>
      </q-item>
    </q-card-section>
    <q-card-section class="q-pt-none">
      <q-input dense v-model="item.address" autofocus @keyup.enter="clickOkButton" />
    </q-card-section>
    <q-card-actions align="right" class="text-primary">
      <q-btn flat label="Cancel" v-close-popup />
      <q-btn flat ref="ok-button" label="Ok" v-close-popup @click="commitEdit" />
    </q-card-actions>
  </q-card>
</template>
