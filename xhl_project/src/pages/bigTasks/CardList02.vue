<script setup lang="js">
import { date, useQuasar } from 'quasar'
const $q = useQuasar()
defineProps({ items: { type: Array, default: () => [] } })
const emit = defineEmits(['onClick', 'onAddStar', 'onEdit', 'onDelete'])
function getTimeStamp(time) {
  return date.formatDate(time, 'Do MMM YYYY, HH:mm:ss')
}
</script>

<template>
  <q-list v-if="items.length && $q.screen.gt.xs" bordered separator>
    <q-item v-for="item in items" :key="item.id" clickable @click="emit('onClick', item)">
      <q-item-section avatar>
        <div class="column flex-center">
          <q-avatar size="2rem"><img :src="item.owner.avatar" /></q-avatar>
          <div>{{ item.owner.name }}</div>
        </div>
      </q-item-section>
      <q-item-section>
        <q-item-label>{{ item.title }}</q-item-label>
        <q-item-label caption>{{ getTimeStamp(item.modify_time) }}</q-item-label>
      </q-item-section>
      <q-item-section side>
        <div class="row no-wrap">
          <q-btn
            color="accent"
            flat
            icon="thumb_up"
            :label="String(item.star)"
            stack
            aria-label="Star article"
            @click.stop="emit('onAddStar', item)"
          />
          <q-btn
            color="negative"
            flat
            icon="delete"
            aria-label="Delete article"
            @click.stop="emit('onDelete', item)"
          />
          <q-btn
            color="primary"
            flat
            icon="edit"
            aria-label="Edit article"
            @click.stop="emit('onEdit', item)"
          />
        </div>
      </q-item-section>
    </q-item>
  </q-list>
  <div v-else-if="items.length" class="column q-gutter-sm">
    <q-card v-for="item in items" :key="item.id" @click="emit('onClick', item)">
      <q-card-section class="q-pb-none">
        <q-item class="q-pa-none">
          <q-item-section avatar>
            <div class="column flex-center">
              <q-avatar size="2rem"><img :src="item.owner.avatar" /></q-avatar>
              <div>{{ item.owner.name }}</div>
            </div>
          </q-item-section>
          <q-item-section>
            <q-item-label>{{ item.title }}</q-item-label>
            <q-item-label caption>{{ getTimeStamp(item.modify_time) }}</q-item-label>
          </q-item-section>
        </q-item>
      </q-card-section>
      <q-card-section class="row q-pt-none">
        <div class="col">
          <q-btn
            color="accent"
            flat
            icon="thumb_up"
            :label="String(item.star)"
            aria-label="Star article"
            @click.stop="emit('onAddStar', item)"
          />
        </div>
        <div class="col row justify-center">
          <q-btn
            color="negative"
            flat
            icon="delete"
            aria-label="Delete article"
            @click.stop="emit('onDelete', item)"
          />
        </div>
        <div class="col row justify-end">
          <q-btn
            color="primary"
            flat
            icon="edit"
            aria-label="Edit article"
            @click.stop="emit('onEdit', item)"
          />
        </div>
      </q-card-section>
    </q-card>
  </div>
  <div v-else class="row flex-center"><q-chip>No articles</q-chip></div>
</template>
