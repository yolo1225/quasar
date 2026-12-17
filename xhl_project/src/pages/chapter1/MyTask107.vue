<script setup lang="js">
import MyItem from '@/components/chapter1/MyItem107.vue'
</script>

<template>
  <q-banner class="bg-secondary text-white">徐何乐 24211860112</q-banner>
  <div class="q-pa-sm">
    <q-list bordered separator>
      <my-item />
      <my-item>
        <q-btn color="accent" round flat icon="delete"></q-btn>
      </my-item>
      <my-item letter="B">
        <template #default>
          <q-btn color="red" round flat icon="delete_sweep"></q-btn>
        </template>
      </my-item>
      <my-item letter="C">
        <template v-slot:default>
          <q-btn color="negative" round flat icon="cancel"></q-btn>
        </template>
      </my-item>
      <my-item letter="K" name="Tom5" phone="2222">
        <template #bottom>
          <div class="row q-gutter-sm justify-end items-center">
            <span style="font-size: small">Bottom slot</span>
            <q-btn color="negative" round flat icon="delete" size="sm" />
            <q-btn color="primary" round flat icon="edit" size="sm" />
            <q-btn color="red" round flat icon="favorite" size="sm" />
          </div>
        </template>
        <template #default>
          <q-chip icon="delete" color="primary" text-color="white" square>
            Replace the default slot
          </q-chip>
        </template>
        <template #middle>
          <div class="row q-gutter-sm justify-end items-center">
            <span style="font-size: 0.8rem">Middle slot</span>
            <q-avatar size="2rem">
              <img src="https://cdn.quasar.dev/img/avatar1.jpg" />
            </q-avatar>
          </div>
        </template>
      </my-item>
    </q-list>
  </div>
</template>
