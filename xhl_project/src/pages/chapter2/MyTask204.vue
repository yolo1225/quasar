<script setup lang="js">
import { ref } from 'vue'

const shape = ref('home')
const color = ref('black')
const selection = ref([])
</script>

<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>

  <div class="column q-pa-sm q-gutter-sm">
    <div class="row q-col-gutter-sm">
      <div class="col">
        <q-radio v-model="shape" val="home" label="Home" />
      </div>
      <div class="col">
        <q-radio v-model="shape" val="place" label="Place" />
      </div>
      <div class="col">
        <q-radio v-model="shape" val="menu" label="Menu" />
      </div>
      <div class="col">
        <q-radio v-model="shape" val="phone" label="Phone" />
      </div>
    </div>

    <div class="row q-col-gutter-sm">
      <div class="col">
        <q-radio v-model="color" val="red" label="Red" />
      </div>
      <div class="col">
        <q-radio v-model="color" val="green" label="Green" />
      </div>
      <div class="col">
        <q-radio v-model="color" val="blue" label="Blue" />
      </div>
      <div class="col">
        <q-radio v-model="color" val="black" label="Black" />
      </div>
    </div>

    <div class="row justify-center">
      <q-icon :name="shape" size="3rem" :color="color" />
    </div>

    <q-separator />

    <div class="row q-gutter-sm">
      <q-checkbox v-model="selection" val="teal" label="Teal" color="teal" />
      <q-checkbox v-model="selection" val="orange" label="Orange" color="orange" />
      <q-checkbox v-model="selection" val="red" label="Red" color="red" />
      <q-checkbox v-model="selection" val="cyan" label="Cyan" color="cyan" />
    </div>

    <div class="q-px-sm">
      The checkbox data: <strong>{{ selection }}</strong>
    </div>
  </div>
</template>
