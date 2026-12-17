<script setup lang="js">
import { date } from 'quasar'

defineProps({
  items: { type: Array, default: () => [] },
})

const emit = defineEmits(['onClick', 'onAddStar'])

function formatTime(value) {
  return date.formatDate(value, 'YYYY Do MMM, HH:mm:ss')
}
</script>

<template>
  <q-list v-if="items.length" bordered separator>
    <q-item v-for="item in items" :key="item.id" clickable @click="emit('onClick', item)">
      <q-item-section avatar>
        <div class="column items-center">
          <q-avatar size="2rem">
            <img :src="item.owner?.avatar" />
          </q-avatar>
          <span class="text-caption">{{ item.owner?.name }}</span>
        </div>
      </q-item-section>
      <q-item-section>
        <q-item-label>{{ item.title }}</q-item-label>
        <q-item-label caption>{{ formatTime(item.modify_time) }}</q-item-label>
      </q-item-section>
      <q-item-section side>
        <q-btn flat stack color="teal" icon="thumb_up" @click.stop="emit('onAddStar', item)">
          {{ item.star }}
        </q-btn>
      </q-item-section>
    </q-item>
  </q-list>
  <div v-else class="row justify-center q-pa-lg">
    <q-chip outline color="grey-7">No articles</q-chip>
  </div>
</template>
