<script setup lang="js">
import { ref,watch,computed } from 'vue'
import { sprintf } from 'sprintf-js'
const contacts=Array.from({length:10},(_v,idx)=>{
  return {
    id:idx + 1,
    name:sprintf('xhl%02d',idx),
    phone:sprintf('%06d',idx+660000),

  }

});
const searchRef=ref("")
const filterData=computed(()=>{
  return contacts.filter(v=>{
    let exp = new RegExp(searchRef.value,'i')
    return exp.test(v.name) || exp.test(v.phone)
  })
})
watch(searchRef,(newVal)=>{
  console.log('searchRef changes:',newVal,new Date().toLocaleTimeString())
})
</script>

<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
  <div class="q-pa-sm">
    <div class="column q-gutter-sm">
      <q-input v-model="searchRef"
               label="Search contacts"
               maxlength="12">
      </q-input>
      <p>filterData:{{filterData}}</p>
    </div>
  </div>
</template>

<style scoped>
p {
  white-space: pre-wrap;
  word-break: break-all;
  tab-size: 2;
  padding: 5px;
  border: 1px solid #ccc;
}
</style>
