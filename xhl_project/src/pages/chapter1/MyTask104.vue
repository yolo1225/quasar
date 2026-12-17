<script setup lang="js">
import { sprintf } from 'sprintf-js'
import { ref, watchEffect} from 'vue'
const contacts = Array.from({ length: 10 }, (_v, idx) => {
  return {
    id: idx + 1,
    name: sprintf('Tom%02d', idx),
    phone: sprintf('%06d', 660000 + idx),
  }
})
const searchRef = ref('')
const filterData = ref([])
watchEffect(() => {

  let exp = new RegExp(searchRef.value, 'i')
  filterData.value = contacts.filter((v) =>
              exp.test(v.name) || exp.test(v.phone))
})
</script>

<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
  <div class="q-pa-sm">
    <div class="column q-gutter-sm">
      <q-input v-model="searchRef" label="Search contacts" maxlength="12">
      </q-input>
      <q-list bordered separator>
        <q-item v-for="(item) in filterData"
                :key="item.id"
                clickable v-ripple>
          <q-item-section>{{ item.name }}</q-item-section>
          <q-item-section>{{ item.phone }}</q-item-section>
        </q-item>
      </q-list>
      <p>filterData:{{ filterData }}</p>
    </div>
  </div>
</template>
