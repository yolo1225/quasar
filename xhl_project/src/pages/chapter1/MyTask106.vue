<script setup lang="js">
import MySearch from '@/components/chapter1/MySearch105.vue'
import MyContacts from '@/components/chapter1/MyContacts106.vue'
import {sprintf} from 'sprintf-js'
import { computed, ref} from 'vue'
const searchRef=ref('')
const data=Array.from({length:20},(_v,idx)=>{
  return {
    id:idx+1,
    name:sprintf('Tom%02d',idx),
    phone:sprintf('%06d',550000+idx),
    avatar:sprintf('https://cdn.quasar.dev/img/avatar%d.jpg',idx%4+1),
    letter:String.fromCharCode('A'.charCodeAt(0)+idx),
  }
})
const filterData=computed(()=>{
  let exp=new RegExp(searchRef.value,'i')
  return data.filter((v)=>{
    return exp.test(v.name)||exp.test(v.phone)||exp.test(v.letter)
  })
})
const idRef=ref()
function contactOnClick(id){
  console.log('onContactOnClick','id=',id)
  idRef.value=id
}
</script>
<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
  <div class="q-pa-sm">
    <my-search v-model.trim="searchRef"/>
    <my-contacts :contacts="filterData" @on-click="contactOnClick"/>
    <p>Clicked id:{{idRef}}</p>
  </div>
</template>
