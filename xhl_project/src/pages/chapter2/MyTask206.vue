
<script setup lang="js">
import { reactive } from 'vue'
import MyDialog from '@/components/chapter2/MyDialog206.vue'

const options = Array.from({ length: 5 }, (_v, i) => {
  return `avatar${i + 1}.jpg`
})

const contacts_raw = Array.from({ length: 6 }, (_v, i) => {
  return {
    avatar: `https://cdn.quasar.dev/img/avatar${(i % 5) + 1}.jpg`,
    name: options[i % options.length],
    address: `Zhejiang wenzhou ${i}`,
    id: i + 1,
  }
})

const contacts = reactive(contacts_raw)

function update(item, updatedItem) {
  console.log('update item', item, 'updatedItem', updatedItem)
  Object.assign(item, updatedItem)
}
</script>

<template>
  <div class="q-pa q-gutter-sm">
    <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
    <q-list bordered separator>
      <q-item v-for="item in contacts" :key="item.id">
        <q-item-section avatar>
          <q-avatar>
            <q-img :src="item.avatar" />
          </q-avatar>
        </q-item-section>
        <q-item-section>
          <q-item-label>{{ item.name }}</q-item-label>
          <q-item-label caption>{{ item.address }}</q-item-label>
        </q-item-section>
        <q-space></q-space>

        <q-item-section side>
          <q-btn flat dense icon="edit" color="primary">
            <q-popup-proxy>

              <my-dialog :data="item" @on-submit="(v) => update(item, v)" :options="options">
              </my-dialog>
            </q-popup-proxy>
          </q-btn>
        </q-item-section>
      </q-item>
    </q-list>
  </div>
</template>
