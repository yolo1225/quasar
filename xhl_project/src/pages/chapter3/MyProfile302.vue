<script setup lang="js">
import { useRoute } from 'vue-router'
import { computed } from 'vue'

const route = useRoute()
const props = defineProps({
  id: String,
  name: String,
  age: String,
  login: { type: String, default: 'true' },
})
console.log(props)

const propsComputed = computed(() => ({
  id: Number(props.id),
  name: props.name,
  age: Number(props.age),
  login: props.login.toLowerCase() === 'true',
}))
</script>

<template>
  <div class="bg-secondary text-white">
    <p>This is PersonInfo page</p>
    <p>props:{{ props }}</p>
    <p>props computed: {{ propsComputed }}</p>
    <p>route.query:{{ route.query }}</p>
    <p>route.params:{{ route.params }}</p>
    <p>route.path:{{ route.path }}</p>
    <p>route: {{ route }}</p>
  </div>
</template>
