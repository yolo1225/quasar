<script setup lang="js">
import { reactive } from 'vue'
const props = defineProps({ data: { type: Object, required: true } })
const visible = defineModel({ type: Boolean, default: false })
const emit = defineEmits(['submit'])
const item = reactive(JSON.parse(JSON.stringify(props.data)))
function submit() {
  emit('submit', item)
}
</script>

<template>
  <q-dialog v-model="visible" persistent>
    <q-card style="width: 400px; max-width: calc(100vw - 32px)">
      <q-card-section>
        <div class="text-h6">Edit for Article id={{ item.id }}</div>
      </q-card-section>
      <q-card-section class="q-pt-none">
        <q-input
          v-model.trim="item.title"
          dense
          autofocus
          autogrow
          type="textarea"
          label="Title"
          @keyup.enter="submit"
        />
      </q-card-section>
      <q-card-actions align="right" class="text-primary">
        <q-btn flat label="Cancel" v-close-popup />
        <q-btn flat label="OK" @click="submit" />
      </q-card-actions>
    </q-card>
  </q-dialog>
</template>
