<script setup lang="js">
import { computed, ref, useTemplateRef, watch } from 'vue'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const KEY_ITEM = 'my-editor-404'
const content = defineModel({ type: String, default: '' })
const emit = defineEmits(['onSave'])
const editorRef = useTemplateRef('editorRef')
const processing = ref(false)

try {
  if (!content.value) content.value = localStorage.getItem(KEY_ITEM) ?? ''
} catch {
  $q.notify({ type: 'warning', message: '无法读取本地草稿' })
}

watch(content, (value) => {
  try {
    localStorage.setItem(KEY_ITEM, value)
  } catch {
    $q.notify({ type: 'warning', message: '本地草稿保存失败，可能已超出存储空间' })
  }
})

const toolbar = computed(() => [
  ...($q.screen.gt.xs ? [['bold', 'italic', 'underline']] : []),
  ['left', 'center', 'right', 'justify'],
  ['upload-image'],
  ['save'],
  ['clear'],
  ...($q.screen.gt.xs ? [['viewsource', 'removeFormat']] : []),
])

const definitions = {
  'upload-image': {
    tip: 'select file or paste file',
    icon: 'image',
    handler: () => {
      const input = document.createElement('input')
      input.type = 'file'
      input.accept = 'image/*'
      input.multiple = true
      input.onchange = () => handleImageFiles(Array.from(input.files ?? []))
      input.click()
    },
  },
  save: { tip: 'save the editor', icon: 'save', handler: () => emit('onSave') },
  clear: {
    tip: 'clear the editor',
    icon: 'clear',
    handler: () => {
      content.value = ''
    },
  },
}

async function handleImageFiles(files) {
  if (processing.value) return
  processing.value = true
  const hideLoading = $q.loading.show({ group: 'editor-404', message: 'Dealing the file ...' })
  try {
    // 顺序插入图片，保持选取或粘贴时的排列顺序。
    for (const file of files) {
      if (!file.type.startsWith('image/')) {
        $q.notify({ type: 'negative', message: 'Choose an image file' })
        continue
      }
      try {
        const compressed = await compressImage(file)
        insertImageToEditor(await fileToBase64(compressed), file.name)
      } catch {
        $q.notify({ type: 'negative', message: `Failed to upload file: ${file.name}` })
      }
    }
  } finally {
    processing.value = false
    hideLoading()
  }
}

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(reader.result)
    reader.onerror = () => reject(reader.error)
    reader.readAsDataURL(file)
  })
}

function compressImage(file, maxWidth = 1200, maxHeight = 1200, quality = 0.8) {
  return new Promise((resolve, reject) => {
    const objectUrl = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => {
      URL.revokeObjectURL(objectUrl)
      try {
        const ratio = Math.min(1, maxWidth / img.width, maxHeight / img.height)
        const canvas = document.createElement('canvas')
        canvas.width = Math.max(1, Math.round(img.width * ratio))
        canvas.height = Math.max(1, Math.round(img.height * ratio))
        const ctx = canvas.getContext('2d')
        if (!ctx) {
          resolve(file)
          return
        }
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
        canvas.toBlob(
          (blob) => {
            resolve(
              blob
                ? new File([blob], file.name, { type: blob.type, lastModified: Date.now() })
                : file,
            )
          },
          file.type,
          quality,
        )
      } catch (error) {
        reject(error)
      }
    }
    img.onerror = () => {
      URL.revokeObjectURL(objectUrl)
      reject(new Error('Invalid image'))
    }
    img.src = objectUrl
  })
}

function insertImageToEditor(base64, fileName) {
  const img = document.createElement('img')
  img.src = base64
  img.alt = fileName
  img.style.cssText = 'max-width: 100%; height: auto;'
  const editor = editorRef.value
  if (editor?.caret) {
    editor.caret.restore()
    editor.runCmd('insertHTML', img.outerHTML)
  } else {
    content.value += img.outerHTML
  }
}

function handlePaste(event) {
  const items = Array.from(event.clipboardData?.items ?? [])
  const images = items.filter((item) => item.type.startsWith('image/'))
  if (!images.length) return
  event.preventDefault()
  event.stopPropagation()
  event.stopImmediatePropagation()
  handleImageFiles(images.map((item) => item.getAsFile()).filter(Boolean))
}

const contentSize = computed(() => {
  const bytes = new Blob([content.value]).size
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1)
  return `${parseFloat((bytes / 1024 ** index).toFixed(2))} ${units[index]}`
})
</script>

<template>
  <div>
    <q-editor
      ref="editorRef"
      v-model="content"
      :definitions="definitions"
      :toolbar="toolbar"
      min-height="10rem"
      @paste="handlePaste"
    />
    <div class="q-mt-sm text-caption text-grey" role="status">Article size: {{ contentSize }}</div>
  </div>
</template>

<style scoped>
:deep(.q-editor__content p) {
  line-height: 1.6 !important;
  text-align: justify !important;
  hyphens: auto;
  overflow-wrap: anywhere;
  margin: 0 0 8px !important;
  padding: 0 !important;
  text-indent: 1em !important;
}
:deep(.q-editor__content .vsbcontent_img) {
  text-align: center !important;
  text-indent: 0 !important;
  margin: 15px 0 !important;
}
:deep(.q-editor__content img) {
  max-width: 100%;
  height: auto;
  display: block;
  margin: 15px auto !important;
}
</style>
