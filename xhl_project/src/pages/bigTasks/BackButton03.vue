<script setup lang="js">
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <q-btn flat icon="arrow_back" aria-label="返回" @click="router.go(-1)" />
</template>
