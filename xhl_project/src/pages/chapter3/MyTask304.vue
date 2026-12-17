<script setup lang="js">
import { ref } from 'vue'
import MyFlight303 from './MyFlight303.vue'
import MyNews302 from './MyNews302.vue'
import MyVolume303 from './MyVolume303.vue'

const tab = ref('volume')
</script>

<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
  <q-tabs
    v-model="tab"
    align="justify"
    dense
    indicator-color="yellow"
    active-color="yellow"
    class="bg-primary text-white shadow-3"
  >
    <q-tab name="volume" icon="tune" label="MyVolume" no-caps />
    <q-tab name="news" icon="newspaper" label="MyNews" no-caps />
    <q-tab name="flight" icon="search" label="MyFlight" no-caps />
  </q-tabs>
  <q-banner class="bg-purple text-white">tab:{{ tab }}</q-banner>
  <q-tab-panels
    v-model="tab"
    animated
    transition-prev="scale"
    transition-next="scale"
    swipeable
    infinite
    keep-alive
    keep-alive-exclude="news"
    class="shadow-2 rounded-borders"
  >
    <q-tab-panel name="volume" class="bg-orange-1 text-dark text-center">
      <MyVolume303 />
    </q-tab-panel>
    <q-tab-panel name="news" class="bg-secondary text-white text-left">
      <MyNews302 />
    </q-tab-panel>
    <q-tab-panel name="flight" class="bg-lime-1 text-dark">
      <MyFlight303 />
    </q-tab-panel>
  </q-tab-panels>
</template>
