<script setup lang="js">
import { sprintf } from 'sprintf-js'
import { ref } from 'vue'
import MyList from '@/components/chapter1/MyList108.vue'

const data = Array.from({ length: 2 }, (_v, idx) => ({
  id: idx + 1,
  name: sprintf('%s%02d', String.fromCharCode('a'.charCodeAt(0) + idx), idx),
  phone: sprintf('%06d', 550000 + idx),
  avatar: sprintf('https://cdn.quasar.dev/img/avatar%d.jpg', (idx % 4) + 1),
}))

const dataRef = ref(data)

function onClickFn(item) {
  console.log(onClickFn.name, item)
}

function onDeleteFn(item) {
  console.log(onDeleteFn.name, item)
}

function onEditFn(item) {
  console.log(onEditFn.name, item)
}
</script>

<template>
  <q-banner class="bg-secondary text-white">徐何乐 24211860112</q-banner>
  <div class="q-pa-sm">
    <my-list :data="dataRef" @on-delete="onDeleteFn" @on-edit="onEditFn" @on-click="onClickFn" />
    <q-banner class="bg-teal text-white">To use scoped slot to render avatar</q-banner>
    <my-list :data="dataRef" @on-click="onClickFn">
      <template #avatar="scope">
        <q-avatar>
          <img :src="scope.item.avatar" />
        </q-avatar>
      </template>
      <template v-slot="scope">
        <q-btn round color="negative" flat icon="delete" @click.stop="onDeleteFn(scope.item)" />
      </template>
      <template v-slot:bottom="scope">
        <q-btn round color="teal" flat icon="edit" @click="onEditFn(scope.item)" />
      </template>
    </my-list>
  </div>
</template>
