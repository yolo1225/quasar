<script setup lang="js">
const props = defineProps({
  label: { type: String, default: 'Search articles' },
  maxLength: { type: Number, default: 12 },
  beforeIcon: { type: String, default: 'article' },
})

const search = defineModel({ type: String, default: '' })
const emit = defineEmits(['onSearch'])
</script>

<template>
  <q-input
    v-model="search"
    outlined
    dense
    clearable
    :label="props.label"
    :maxlength="props.maxLength"
  >
    <template #prepend>
      <q-icon :name="props.beforeIcon" />
    </template>
    <template #append>
      <q-icon name="search" class="cursor-pointer" @click="emit('onSearch', search ?? '')" />
    </template>
  </q-input>
</template>
