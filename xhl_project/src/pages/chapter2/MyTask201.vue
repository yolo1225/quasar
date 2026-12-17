<script setup lang="js">
import { ref, watchEffect } from 'vue'

const colors = Array.from({ length: 14 }, (_v, idx) => {
  return 'blue-' + (idx + 1)
})
console.log('colors', colors)

const row_options = ['row', 'column', 'row reverse', 'column reverse']
const wrap_options = ['wrap', 'no-wrap', 'reverse-wrap']

const rowRef = ref(row_options[0])
const wrapRef = ref(wrap_options[0])
const classRef = ref(rowRef.value + ' ' + wrapRef.value)

watchEffect(() => {
  classRef.value = rowRef.value + ' ' + wrapRef.value
})
</script>

<template>
  <q-banner class="bg-secondary text-white">徐何乐 24211860112</q-banner>

  <div class="q-pa-sm q-gutter-sm">
    <q-select v-model="rowRef" :options="row_options" outlined
              rounded label="row attribute"></q-select>

    <q-select v-model="wrapRef" :options="wrap_options" outlined
              rounded label="wrap attribute"></q-select>

    <div :class="classRef" class="example q-gutter-sm" style="height: 50vh">
      <div v-for="(color, idx) in colors" :key="idx"
      :class="`bg-${color} text-red q-pa-sm`">{{ color }}</div>
  </div>
  </div>
</template>

<style scoped>
.example > div {
  height: 3rem;
  width: 5rem;
  border: 1px solid rgba(51, 51, 51, 0.5);
}
</style>
