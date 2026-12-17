<script setup lang="js">
const props = defineProps(['data'])
const emits = defineEmits(['onClick', 'onDelete', 'onEdit'])
</script>

<template>
  <q-list bordered separator>
    <q-item
      v-for="item in props.data"
      :key="item.id"
      clickable
      v-ripple
      @click="emits('onClick', item)"
    >
      <q-item-section avatar>
        <slot name="avatar" :item="item">
          <q-avatar color="teal" text-color="white">
            {{ item.name[0].toUpperCase() }}
          </q-avatar>
        </slot>
      </q-item-section>
      <q-item-section>
        <q-item-label>{{ item.name }}</q-item-label>
        <q-item-label caption>{{ item.phone }}</q-item-label>
      </q-item-section>
      <q-item-section side top>
        <div class="column q-gutter-sm">
          <slot :id="item.id" :item="item">
            <q-btn
              round
              color="negative"
              flat
              icon="delete"
              @click.stop="emits('onDelete', item)"
            />
          </slot>
          <slot name="bottom" :item="item">
            <q-btn round color="teal" flat icon="edit" @click.stop="emits('onEdit', item)" />
          </slot>
        </div>
      </q-item-section>
    </q-item>
  </q-list>
</template>
