<script setup lang="js">
import { reactive } from 'vue'

const colorArray = ['primary', 'secondary', 'accent', 'info', 'positive', 'negative']
const shapeArray = ['round', 'square']

const styleReactive = reactive({
  color: colorArray[0],
  shape: shapeArray[0],
})

let index = 0

function changeStyle() {
  index++
  styleReactive.color = colorArray[index % colorArray.length]
  styleReactive.shape = shapeArray[index % shapeArray.length]
}
</script>

<template>
  <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>

  <div class="q-pa-md column items-center q-gutter-md">
    <q-btn :color="styleReactive.color" @click="changeStyle"> Change style </q-btn>

    <q-btn
      color="primary"
      :round="styleReactive.shape === 'round'"
      :square="styleReactive.shape === 'square'"
      icon="shape_line"
      @click="changeStyle"
    />

    <p>styleReactive:{{ styleReactive }}</p>
  </div>
</template>
