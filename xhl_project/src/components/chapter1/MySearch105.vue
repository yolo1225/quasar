<script setup lang="js">

const props=defineProps({
  label:{
    type:String,
    default:'Search'
  },
  maxLength:{
    type:Number,
    default:12
  },
  beforeIcon:{
    type:String,
    default:'contact_phone'
  },

})
const searchRef = defineModel()
const emits = defineEmits(['onSearch'])
</script>
<template>
  <q-input v-model="searchRef"
        :label="props.label"
        :maxlength="props.maxLength">
    <template v-slot:before>
      <q-icon :name="props.beforeIcon" />
    </template>
    <template v-slot:append>
      <q-icon
        v-if="searchRef"
        name="close"
        @click="searchRef = ''"
        class="cursor-pointer"
      />
      <q-icon name="search" @click="emits('onSearch',searchRef)" />
    </template>
  </q-input>
</template>
