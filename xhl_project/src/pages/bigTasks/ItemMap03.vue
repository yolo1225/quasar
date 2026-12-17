<script setup>
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { gcjToWgs, wgsToGcj, loadMapSdk } from './mapUtils'
const props = defineProps({
  items: { type: Array, default: () => [] },
  latitude: { type: Number, default: null },
  longitude: { type: Number, default: null },
  selectable: Boolean,
  selectedId: { type: Number, default: null },
})
const emit = defineEmits(['select', 'pick'])
const container = ref(null),
  error = ref(''),
  loading = ref(false)
let map,
  sdk,
  markers = [],
  active = true
function clearMarkers() {
  for (const { marker, button, click } of markers) {
    button?.removeEventListener('click', click)
    map?.remove(marker)
  }
  markers = []
}
function render() {
  if (!map) return
  clearMarkers()
  for (const item of props.items) {
    if (item.latitude == null || item.longitude == null) continue
    const badge = document.createElement('button')
    badge.type = 'button'
    const lost = item.type === 0
    badge.textContent = `${lost ? '寻物' : '招领'}${item.status === 2 ? (lost ? ' · 已找回' : ' · 已认领') : ''}`
    badge.setAttribute('aria-label', item.title || '查看线索')
    badge.className = `sg-map-marker sg-type ${lost ? 'sg-type--lost' : 'sg-type--found'}`
    if (item.id === props.selectedId) badge.classList.add('sg-map-marker--selected')
    const marker = new sdk.Marker({
      position: wgsToGcj(item.longitude, item.latitude),
      content: badge,
    })
    const click = (event) => {
      event.stopPropagation()
      emit('select', item)
    }
    badge.addEventListener('click', click)
    map.add(marker)
    markers.push({ marker, button: badge, click })
  }
  if (props.latitude != null && props.longitude != null) {
    const marker = new sdk.Marker({
      position: wgsToGcj(props.longitude, props.latitude),
      title: '选定位置',
    })
    map.add(marker)
    markers.push({ marker })
  }
}
function pick(event) {
  if (props.selectable) {
    const [longitude, latitude] = gcjToWgs(event.lnglat.getLng(), event.lnglat.getLat())
    emit('pick', { longitude, latitude })
  }
}
function focus(item) {
  if (map && item?.longitude != null && item?.latitude != null)
    map.setZoomAndCenter(16, wgsToGcj(item.longitude, item.latitude))
}
async function init() {
  if (loading.value || map) return
  loading.value = true
  error.value = ''
  try {
    sdk = await loadMapSdk()
    if (!active) return
    map = new sdk.Map(container.value, {
      zoom: 13,
      center:
        props.longitude != null && props.latitude != null
          ? wgsToGcj(props.longitude, props.latitude)
          : [116.397428, 39.90923],
    })
    map.on('click', pick)
    render()
    if (markers.length) map.setFitView(markers.map((x) => x.marker))
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
function locate() {
  if (!navigator.geolocation) {
    error.value = '此设备不支持定位，可在地图选点或填写地点。'
    return
  }
  navigator.geolocation.getCurrentPosition(
    (position) => {
      if (!active) return
      const point = { latitude: position.coords.latitude, longitude: position.coords.longitude }
      emit('pick', point)
      focus(point)
    },
    () => {
      if (active) error.value = '定位失败或权限被拒绝，可在地图选点或填写地点。'
    },
    { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 },
  )
}
watch(() => [props.items, props.latitude, props.longitude, props.selectedId], render, {
  deep: true,
})
watch(
  () => props.selectedId,
  (id) => focus(props.items.find((item) => item.id === id)),
)
onMounted(init)
onBeforeUnmount(() => {
  active = false
  clearMarkers()
  map?.off('click', pick)
  map?.destroy()
  map = null
})
defineExpose({ focus })
</script>
<template>
  <section class="q-mb-md" aria-label="线索地图">
    <div class="row q-gutter-sm q-mb-sm">
      <q-btn
        v-if="selectable"
        outline
        icon="my_location"
        label="使用当前位置"
        @click="locate"
      /><span v-if="selectable" class="text-caption self-center"
        >点击地图选点；位置只在主动操作时读取。</span
      >
    </div>
    <q-banner v-if="error" class="sg-warning" role="status"
      >{{ error }}<q-btn flat label="重试地图" @click="init"
    /></q-banner>
    <div v-if="loading" role="status">正在加载地图…</div>
    <div
      ref="container"
      style="height: 320px; width: 100%; max-width: 100%"
      :style="error ? { display: 'none' } : {}"
    />
    <div v-if="items.length" class="sg-meta">
      本页有坐标的线索
      {{ items.filter((item) => item.latitude != null && item.longitude != null).length }}
      条。无坐标线索可在列表查看。
    </div>
  </section>
</template>
