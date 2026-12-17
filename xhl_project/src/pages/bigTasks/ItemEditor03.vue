<script setup>
import { reactive, ref } from 'vue'
import { useQuasar } from 'quasar'
import { apiPostData, apiPostItem, apiUploadImage } from '@/components/apis/webApi'
import { useAuthStore } from '@/stores/authStore'
import ItemMap03 from './ItemMap03.vue'
import { CATEGORY_OPTIONS } from './itemTypes'
import { apiDeleteData } from '@/components/apis/webApi'
import { ITEM_OPTIONS, ITEM_TYPE } from './itemTypes'
const emit = defineEmits(['saved'])
const auth = useAuthStore()
const $q = useQuasar()
const visible = ref(false)
const saving = ref(false)
const uploading = ref(false)
const data = reactive({})
const error = ref('')
const mapOpen = ref(false)
const savedItem = ref(false)
const resultUnknown = ref(false)
const discard = ref(false)
let pristine = ''
const extraFiles = ref([])
const required = [(v) => Boolean(v?.trim()) || '此项必填']
function open(item = {}) {
  Object.assign(
    data,
    {
      id: 0,
      images: [],
      title: '',
      description: '',
      content: '',
      type: ITEM_TYPE.LOST,
      src: '',
      category: 'other',
      location_text: '',
      latitude: null,
      longitude: null,
    },
    item,
  )
  extraFiles.value = []
  error.value = ''
  mapOpen.value = false
  savedItem.value = false
  resultUnknown.value = false
  pristine = JSON.stringify(data)
  visible.value = true
}
function close() {
  visible.value = false
}
function cancel() {
  if (JSON.stringify(data) !== pristine || extraFiles.value.length) discard.value = true
  else close()
}
function discardEdit() {
  discard.value = false
  close()
}
defineExpose({ open, close })
async function upload(event) {
  const file = event.target.files?.[0]
  if (!file) return
  const allowed = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
  if (!allowed.includes(file.type) || file.size > 5 * 1024 * 1024) {
    $q.notify({ type: 'negative', message: '请选择 5 MB 以内的 JPEG、PNG、WebP 或 GIF 图片' })
    event.target.value = ''
    return
  }
  uploading.value = true
  error.value = ''
  try {
    data.src = await apiUploadImage(file)
    $q.notify({ type: 'positive', message: '封面已上传' })
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  } finally {
    uploading.value = false
    event.target.value = ''
  }
}
async function removeImage(image) {
  try {
    await apiDeleteData(`/items/${data.id}/images/${image.id}`)
    data.images = data.images.filter((row) => row.id !== image.id)
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  }
}
async function save() {
  if (saving.value || uploading.value || resultUnknown.value) return
  saving.value = true
  error.value = ''
  try {
    const saved = await apiPostItem({
      ...data,
      title: data.title.trim(),
      description: data.description.trim(),
    })
    const itemId = saved?.id ?? saved?.data?.id ?? data.id
    savedItem.value = true
    data.id = itemId
    data.images = saved.images || data.images || []
    while (extraFiles.value.length) {
      const file = extraFiles.value[0]
      const form = new FormData()
      form.append('file', file)
      const image = await apiPostData(`/items/${itemId}/images`, form)
      data.images.push(image)
      extraFiles.value.shift()
    }
    visible.value = false
    emit('saved')
    $q.notify({ type: 'positive', message: '线索已保存' })
  } catch (e) {
    if (savedItem.value) emit('saved')
    if (!e.response || e.response.status >= 500) {
      resultUnknown.value = true
      error.value = savedItem.value
        ? '线索已保存，最后一张图片的上传结果待确认。请关闭编辑，在我的发布中核对已关联的图片。'
        : '线索保存结果待确认。请关闭编辑，在我的发布中核对后再操作。'
    } else {
      error.value =
        savedItem.value && extraFiles.value.length
          ? `线索已保存。还有 ${extraFiles.value.length} 张图片待上传，可以重试或关闭。${e.message}`
          : e.message
    }
  } finally {
    saving.value = false
  }
}
function chooseExtra(event) {
  const allowed = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
  const files = [...event.target.files]
  if (
    files.length + data.images.length > 5 ||
    files.some((file) => !allowed.includes(file.type) || file.size > 5 * 1024 * 1024)
  ) {
    error.value = '最多保留 5 张附加图片，每张不超过 5 MB。'
    event.target.value = ''
    return
  }
  error.value = ''
  extraFiles.value = files
}
</script>
<template>
  <q-dialog v-model="visible" persistent>
    <q-card class="sg-theme sg-dialog">
      <q-form aria-label="线索编辑" @submit.prevent="save">
        <q-card-section
          ><h2 class="sg-title">{{ data.id ? '编辑线索' : '发布线索' }}</h2></q-card-section
        >
        <q-card-section class="q-gutter-md">
          <h3 class="sg-clue-name">基本信息</h3>
          <q-btn-toggle
            v-model="data.type"
            :options="ITEM_OPTIONS"
            :disable="saving"
            toggle-color="primary"
          />
          <q-input
            v-model="data.title"
            outlined
            label="物品名称（必填）"
            maxlength="100"
            :rules="required"
            lazy-rules
            :disable="saving"
          />
          <q-select
            v-model="data.category"
            :options="CATEGORY_OPTIONS"
            emit-value
            map-options
            label="物品类别"
            outlined
            popup-content-class="sg-theme sg-menu"
            :disable="saving"
          />
          <q-input
            v-model="data.description"
            outlined
            label="物品描述（必填）"
            type="textarea"
            maxlength="1000"
            :rules="required"
            lazy-rules
            :disable="saving"
          />
          <q-input
            v-model="data.content"
            outlined
            label="补充说明"
            type="textarea"
            maxlength="10000"
            :disable="saving"
          />
          <q-separator />
          <h3 class="sg-clue-name">图片</h3>
          <label class="block">
            <span class="block">封面（最大 5 MB）</span>
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp,image/gif"
              :disabled="saving || uploading"
              @change="upload"
            />
          </label>
          <q-linear-progress v-if="uploading" indeterminate />
          <q-img
            v-if="data.src"
            class="sg-photo"
            :src="auth.getFullUrlPath(data.src)"
            :alt="data.title || '封面预览'"
            style="max-height: 220px"
          />
          <label class="block">
            <span class="block">附加图片（最多 5 张，每张 5 MB）</span>
            <input
              type="file"
              multiple
              accept="image/jpeg,image/png,image/webp,image/gif"
              :disabled="saving"
              @change="chooseExtra"
            />
          </label>
          <div v-for="image in data.images" :key="image.id" class="row items-center">
            <q-img
              :src="auth.getFullUrlPath(image.url)"
              alt="已上传的图片"
              style="width: 80px; height: 80px"
            />
            <q-btn flat label="移除此图" :disable="saving" @click="removeImage(image)" />
          </div>
          <div
            v-for="(file, index) in extraFiles"
            :key="file.name + index"
            class="row items-center"
          >
            {{ file.name
            }}<q-btn flat label="取消上传" :disable="saving" @click="extraFiles.splice(index, 1)" />
          </div>
          <q-separator />
          <h3 class="sg-clue-name">地点</h3>
          <q-input
            v-model="data.location_text"
            outlined
            label="地点"
            maxlength="200"
            :disable="saving"
          />
          <q-btn
            flat
            icon="map"
            :label="mapOpen ? '收起地图' : '在地图选点'"
            @click="mapOpen = !mapOpen"
          />
          <ItemMap03
            v-if="mapOpen"
            selectable
            :latitude="data.latitude === '' ? null : data.latitude"
            :longitude="data.longitude === '' ? null : data.longitude"
            @pick="Object.assign(data, $event)"
          />
          <div class="row q-col-gutter-sm">
            <q-input
              v-model.number="data.latitude"
              class="col-6"
              outlined
              label="纬度（选填）"
              type="number"
            />
            <q-input
              v-model.number="data.longitude"
              class="col-6"
              outlined
              label="经度（选填）"
              type="number"
            />
          </div>
          <q-banner v-if="error" class="sg-warning" role="alert">{{ error }}</q-banner>
        </q-card-section>
        <q-card-actions align="right">
          <q-btn flat label="取消" :disable="saving || uploading" @click="cancel" />
          <q-btn
            color="primary"
            type="submit"
            :label="savedItem && extraFiles.length ? '重试上传' : data.id ? '保存修改' : '发布线索'"
            :loading="saving"
            :disable="uploading || !auth.isLogin || resultUnknown"
          />
        </q-card-actions>
      </q-form>
    </q-card>
  </q-dialog>
  <q-dialog v-model="discard">
    <q-card class="sg-theme sg-dialog sg-panel">
      <q-card-section><h2 class="sg-title">放弃本次编辑？</h2></q-card-section>
      <q-card-section>未提交的内容和待上传图片将被清除。</q-card-section>
      <q-card-actions align="right">
        <q-btn flat autofocus label="继续编辑" v-close-popup />
        <q-btn color="negative" label="放弃编辑" @click="discardEdit" />
      </q-card-actions>
    </q-card>
  </q-dialog>
</template>
