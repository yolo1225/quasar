<script setup lang="js">
defineProps(['contacts'])
const emits = defineEmits(['onClick'])
</script>
<template>
  <q-list bordered separator>
    <q-item v-for="contact in contacts"
      :key="contact.id"
      class="q-my-sm"
      @click="emits('onClick',contact.id)"
      clickable v-ripple>
      <q-item-section avatar>
        <q-avatar color="primary" text-color="white">
          {{ contact.letter }}
          <q-tooltip>
            id={{contact.id}}
          </q-tooltip>
        </q-avatar>
      </q-item-section>
      <q-item-section>
        <q-item-label>{{ contact.name }}</q-item-label>
        <q-item-label caption lines="1">{{ contact.phone }}</q-item-label>
      </q-item-section>
      <q-item-section side>
        <q-avatar>
          <img :src="contact.avatar" />
        </q-avatar>
      </q-item-section>
    </q-item>
  </q-list>
</template>
