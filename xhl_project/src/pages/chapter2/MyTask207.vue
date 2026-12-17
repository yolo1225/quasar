<script setup lang="js">
import { ref } from 'vue'

const columns = [
  {
    name: 'index',
    label: '#',
    field: 'index',
    sortable: true,
    sortOrder: 'ad',
  },
  {
    name: 'name',
    required: true,
    label: 'Dessert (100g serving)',
    align: 'left',
    field: (row) => row.name,
    sortable: true,
  },
  {
    name: 'calories',
    align: 'center',
    label: 'Calories',
    field: 'calories',
    sortable: true,
  },
  { name: 'fat', label: 'Fat (%)', field: 'fat', sortable: true },
  { name: 'operation', label: 'Operation', field: 'operation' },
]

const seed = [
  {
    name: 'Frozen Yogurt',
    calories: 159,
    fat: 16,
  },
  {
    name: 'Ice cream sandwich',
    calories: 237,
    fat: 19,
  },
]

let rows = []

function deleteData(props) {
  let idx = rowsRef.value.indexOf(props.row)
  console.log('props', props, 'props.rowIndex', props.rowIndex, 'found index', idx)
  rowsRef.value.splice(idx, 1)
}

for (let i = 0; i < 10; i++) {
  rows = rows.concat(seed.map((r) => ({ ...r })))
}

rows.forEach((row, index) => {
  row.index = index
  row.operation = 'Delete'
})

const rowsRef = ref(rows)
console.log('rows', rows, 'rowsRef.value', rowsRef.value)
const pagination = ref({ rowsPerPage: 15 })
</script>

<template>
  <div class="q-pa q-gutter-sm">
    <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
    <q-table
      style="height: 80vh"
      flat
      bordered
      title="Treats"
      :rows="rowsRef"
      :columns="columns"
      row-key="index"
      virtual-scroll
      :pagination="pagination"
    >
      <template #body-cell-name="props">
        <q-td :props="props" class="text-center">
          {{ props.row.name }}
          <q-popup-edit v-model="props.row.name" buttons v-slot="scope">
            <q-input v-model="scope.value" dense autofocus counter @keyup.enter="scope.set" />
          </q-popup-edit>
        </q-td>
      </template>
      <template #body-cell-calories="props">
        <q-td :props="props" class="text-center">
          {{ props.row.calories }}
          <q-popup-edit v-model="props.row.calories" auto-save buttons v-slot="scope">
            <q-input v-model.number="scope.value" dense autofocus @keyup.enter="scope.set" />
          </q-popup-edit>
        </q-td>
      </template>
      <template #body-cell-fat="props">
        <q-td :props="props" class="text-center">
          {{ props.row.fat }}
          <q-popup-edit v-model="props.row.fat" buttons v-slot="scope">
            <q-input v-model.number="scope.value" dense autofocus @keyup.enter="scope.set" />
          </q-popup-edit>
        </q-td>
      </template>
      <template #body-cell-operation="props">
        <q-td :props="props" class="text-center">
          <q-btn dense :label="props.row.operation" color="deep-orange" @click="deleteData(props)">
          </q-btn>
        </q-td>
      </template>
    </q-table>
  </div>
</template>
