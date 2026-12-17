<script setup lang="js">
import { computed, ref } from 'vue'
import * as XLSX from 'xlsx'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const file = ref(null)
const headers = ref([])
const data = ref([])
const loading = ref(false)
const pagination = ref({ rowsPerPage: 15 })

const columns = computed(() =>
  headers.value.map((header, index) => ({
    name: `col${index}`,
    label: header == null ? '' : String(header),
    field: (row) => row[index],
    align: 'left',
    sortable: true,
  })),
)

function handleFileUpload(uploadedFile) {
  if (!uploadedFile) return

  loading.value = true
  headers.value = []
  data.value = []

  const reader = new FileReader()
  reader.onload = (event) => {
    try {
      const workbook = XLSX.read(event.target.result, { type: 'array' })
      const firstSheetName = workbook.SheetNames[0]
      if (!firstSheetName) throw new Error('The workbook has no sheets.')

      const sheet = workbook.Sheets[firstSheetName]
      const jsonData = XLSX.utils.sheet_to_json(sheet, { header: 1, defval: '' })
      headers.value = jsonData[0] ?? []
      data.value = jsonData.slice(1).filter((row) => row.some((cell) => cell !== ''))

      $q.notify({
        type: 'positive',
        message: `Successfully read ${data.value.length} lines`,
      })
    } catch (error) {
      $q.notify({
        type: 'negative',
        message: error?.message ?? JSON.stringify(error),
      })
    } finally {
      loading.value = false
    }
  }
  reader.onerror = () => {
    loading.value = false
    $q.notify({ type: 'negative', message: 'Could not read this file.' })
  }
  reader.readAsArrayBuffer(uploadedFile)
}
</script>

<template>
  <div class="q-pa q-gutter-sm">
    <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
    <q-card>
      <q-card-section>
        <q-file
          v-model="file"
          label="Choose Excel File"
          accept=".xlsx,.xls"
          outlined
          clearable
          :loading="loading"
          @update:model-value="handleFileUpload"
        >
          <template #prepend>
            <q-icon name="attach_file" />
          </template>
          <template #hint>Support .xlsx and .xls file</template>
        </q-file>
      </q-card-section>

      <template v-if="headers.length">
        <q-separator />
        <q-card-section>
          <div class="text-h6 q-mb-md">Preview ( total {{ data.length }} lines)</div>
          <q-table
            :rows="data"
            :columns="columns"
            row-key="index"
            :pagination="pagination"
            flat
            bordered
            class="excel-preview"
          />
        </q-card-section>
      </template>
      <q-card-section v-else-if="!loading" class="text-grey-7">
        Choose an Excel file to preview its first worksheet.
      </q-card-section>
    </q-card>
  </div>
</template>

<style scoped>
.excel-preview :deep(th) {
  font-weight: 600;
}
</style>
