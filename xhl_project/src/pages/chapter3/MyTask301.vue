<script setup lang="js">
import { computed } from 'vue'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const dark = computed({
  get: () => $q.dark.isActive,
  set: (value) => $q.dark.set(value),
})
</script>

<template>
  <div class="q-gutter-sm">
    <q-banner class="bg-primary text-white" inline-actions>
      徐何乐 24211860112
      <template #action>
        <q-toggle
          v-model="dark"
          :label="dark ? 'Dark' : 'Light'"
          checked-icon="dark_mode"
          unchecked-icon="light_mode"
        />
      </template>
    </q-banner>
    <div class="q-pa-sm" style="border: 1px solid #ddd">
      To modify src/components/EssentialLink.vue
    </div>
    <div class="q-pa-sm" style="border: 1px solid #ddd">To modify src/layouts/MainLayout.vue</div>
    <div class="q-pa-sm" style="border: 1px solid #ddd">To modify src/router/routes.js</div>
  </div>
</template>
