<script setup lang="js">
import MySearch from '@/components/chapter1/MySearch105.vue'
import { ref } from 'vue'
const searchRef1 = ref('')
const searchRef2 = ref('')
const searchRef3 = ref('')
const searchRef4 = ref('')
function onSearch3(v){
  console.log('onSearch3:',v)
}
function onSearch4(v){
  console.log('onSearch4:',v)
  searchRef4.value=v
}
</script>
<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
  <div class="q-pa-sm column q-gutter-md">
    <my-search v-model="searchRef1">{{my-search}}</my-search>

    <my-search v-model="searchRef2"
              before-icon="face"
              label="account">
    </my-search>

    <MySearch before-icon="info"
              v-model="searchRef3"
              @onSearch="onSearch3">
    </MySearch>
    <MySearch @on-search="onSearch4" :max-length="3">
    </MySearch>
    <p>searchRef1:{{searchRef1}}</p>
    <p>searchRef2:{{searchRef2}}</p>
    <p>searchRef3:{{searchRef3}}</p>
    <p>searchRef4:{{searchRef4}}</p>
  </div>
</template>
