<script setup lang="js">
import { ref } from 'vue'

const countRef = ref(0)
const countRefObject = ref({
  count: 0
})

function countUp() {
  countRef.value++
  countRefObject.value.count++
}
</script>

<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>

  <div class="q-pa-md">
    <div class="row q-gutter-sm">
      <q-btn color="primary" icon="trending_up" no-caps @click="countUp"> CountUp </q-btn>

      <q-btn color="info" icon="trending_down" no-caps @click="countRef--"> CountRef-- </q-btn>

      <q-btn color="accent" flat icon="trending_down" no-caps @click="countRefObject.count--">
        CountRefObject.count--
      </q-btn>
    </div>

    <div class="q-gutter-sm">
      <p>countRef:{{ countRef }}</p>
      <p>countRefObject:{{ countRefObject }}</p>
    </div>
  </div>
</template>
