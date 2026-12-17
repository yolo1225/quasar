<script setup lang="js">
import { computed, ref } from 'vue'

const justifyOptions = [
  'justify-start',
  'justify-center',
  'justify-end',
  'justify-around',
  'justify-between',
  'justify-evenly',
]

const itemsOptions = ['items-start', 'items-end', 'items-center', 'items-stretch', 'items-baseline']

const contentOptions = ['content-start', 'content-end', 'content-center', 'content-stretch', 'content-between']

const justifyRef = ref(justifyOptions[0])
const itemsRef = ref(itemsOptions[0])
const contentRef = ref(contentOptions[0])

const classRef = computed(() => `${justifyRef.value} ${itemsRef.value} ${contentRef.value}`)
</script>

<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>

  <div class="q-gutter-md q-pa-sm">
    <q-select v-model="justifyRef" :options="justifyOptions" rounded label="justify attribute" />
    <q-select v-model="itemsRef" :options="itemsOptions" rounded label="items attribute" />
    <q-select v-model="contentRef" :options="contentOptions" rounded label="content attribute" />

    <div :class="classRef" class="example row" style="height: 100vh">
      <div v-for="idx in 12" :key="idx" :style="`height: ${3 + (idx % 3)}rem`">
        {{ `Item ${idx}` }}
      </div>
      <div v-for="idx in 3" :key="`primary-${idx}`" class="bg-primary text-white text-h5">
        {{ `Item ${idx}` }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.example > div {
  background: #f2c037;
  border: 1px solid #80303030;
}
</style>
