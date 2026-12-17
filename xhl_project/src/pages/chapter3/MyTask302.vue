<script setup lang="js">
import { Screen } from 'quasar'
import MyNavigation from './MyNavigation302.vue'
</script>

<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
  <div class="q-pa-sm">
    <q-banner v-if="Screen.lt.sm" class="bg-secondary text-white" inline-actions>
      Choose router
      <template #action>
        <q-btn flat icon="list">
          <q-menu>
            <my-navigation />
          </q-menu>
        </q-btn>
      </template>
    </q-banner>
    <my-navigation v-else />
    <div class="q-pt-sm">
      <router-view />
    </div>
  </div>
</template>
