<script setup lang="js">
const props = defineProps({
  letter: {
    type: String,
    default: 'A',
  },
  name: {
    type: String,
    default: 'Tom',
  },
  phone: {
    type: String,
    default: '123456',
  },
})
</script>

<template>
  <q-item clickable v-ripple>
    <q-item-section avatar>
      <q-avatar color="primary" text-color="white">
        {{ props.letter[0].toUpperCase() }}
      </q-avatar>
    </q-item-section>
    <q-item-section>
      <q-item-label>{{ props.name }}</q-item-label>
      <q-item-label caption>{{ props.phone }}</q-item-label>
    </q-item-section>
    <q-item-section side top>
      <div class="column q-gutter-sm">
        <slot>
          <q-btn round color="primary" flat icon="delete"></q-btn>
        </slot>
        <slot name="middle"></slot>
        <slot name="bottom">
          <q-btn round color="primary" flat icon="edit"></q-btn>
        </slot>
      </div>
    </q-item-section>
  </q-item>
</template>
