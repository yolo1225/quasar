<script setup lang="js">
import MyCard from '@/components/chapter2/MyCard203.vue'
</script>

<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>

  <div class="row q-pa-sm q-col-gutter-sm">
    <div v-for="cardNumber in 36" :key="cardNumber" class="col-xs-12 col-sm-6 col-md-4 col-lg-3">
      <my-card />
    </div>
  </div>
</template>
