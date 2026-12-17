<script setup>
import { ref } from 'vue'
import ItemFeed03 from './ItemFeed03.vue'
defineProps({ revision: { type: Number, default: 0 } })
defineEmits(['changed'])
const feed = ref(null)
defineExpose({ openNew: () => feed.value?.openNew() })
</script>
<template>
  <ItemFeed03 ref="feed" :mine="false" :revision="revision" @changed="$emit('changed')" />
</template>
