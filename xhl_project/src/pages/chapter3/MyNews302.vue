<script setup lang="js">
import { useRoute, useRouter } from 'vue-router'
import { reactive, watchEffect } from 'vue'

const route = useRoute()
const router = useRouter()
console.log('route', route)
console.log('router', router)
const queryObj = reactive({})

watchEffect(() => {
  if (route.query?.id) {
    console.log('route.query', route.query)
    queryObj.id = parseInt(route.query.id)
    queryObj.isLogin = String(route.query.login ?? '').toLowerCase() === 'true'
    console.log('parsed queryObj', queryObj)
  }
})
</script>

<template>
  <div class="bg-accent text-white">
    <p>This is MyNews page</p>
    <p>route.query:{{ route.query }}</p>
    <p>route.params:{{ route.params }}</p>
    <p>route.path:{{ route.path }}</p>
    <p>Parsed queryObj:{{ queryObj }}</p>
    <p>route: {{ route }}</p>
  </div>
</template>
