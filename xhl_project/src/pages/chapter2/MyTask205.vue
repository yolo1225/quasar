<script setup lang="js">
import { reactive } from 'vue'

const options = Array.from({ length: 5 }, (_v, i) => {
  return `avatar${i + 1}.jpg`
})

const contacts_raw = Array.from({ length: 20 }, (_v, i) => {
  return {
    avatar: `https://cdn.quasar.dev/img/avatar${(i % 5) + 1}.jpg`,
    name: `avatar${(i % 5) + 1}.jpg`,
    address: `Zhejiang wenzhou ${i}`,
    id: i + 1,
  }
})

const contacts = reactive(contacts_raw)

function update(item, opt) {
  item.avatar = `https://cdn.quasar.dev/img/${opt}`
  item.name = opt
  console.log('item', item)
  console.log('contacts', contacts)
  console.log('contacts_raw', contacts_raw)
}
</script>

<template>
  <div class="q-pa q-gutter-sm">
    <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
    <q-list bordered separator style="max-width: 500px">
      <q-item v-for="item in contacts" :key="item.id">
        <q-item-section avatar>
          <q-avatar>
            <img :src="item.avatar" />
          </q-avatar>
        </q-item-section>
        <q-item-section>
          <q-item-label>{{ item.name }}</q-item-label>
          <q-item-label caption>{{ item.address }}</q-item-label>
        </q-item-section>
        <q-item-section side>
          <q-btn flat dense icon="menu" color="primary">
            <q-menu>
              <q-list dense>
                <q-item v-for="(opt, idx) in options" :key="idx" clickable v-close-popup>
                  <q-item-section @click="update(item, opt)">
                    {{ opt }}
                  </q-item-section>
                </q-item>
              </q-list>
            </q-menu>
          </q-btn>
        </q-item-section>
      </q-item>
    </q-list>
  </div>
</template>
