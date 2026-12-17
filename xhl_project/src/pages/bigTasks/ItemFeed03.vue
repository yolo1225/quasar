<script setup>
import { computed, nextTick, onActivated, onDeactivated, onUnmounted, ref, watch } from 'vue'
import { useQuasar } from 'quasar'
import { useRouter } from 'vue-router'
import {
  apiAddItemStar,
  apiDeleteItem,
  apiGetAllItems,
  apiGetItemById,
  apiGetMine,
  apiGetData,
  apiGetMyItems,
  apiGetComments,
  apiPostComment,
  apiDeleteComment,
  apiUpdateItemStatus,
  apiAddCommentImage,
} from '@/components/apis/webApi'
import { useAuthStore } from '@/stores/authStore'
import ItemMap03 from './ItemMap03.vue'
import { CATEGORY_OPTIONS, categoryLabel } from './itemTypes'
import ItemEditor03 from './ItemEditor03.vue'
import ReportDialog03 from './ReportDialog03.vue'
import { readEventStream } from './eventStream'
import { discoveryState } from './discoveryState'
import { ITEM_OPTIONS, ITEM_TYPE } from './itemTypes'
const props = defineProps({ mine: Boolean, revision: { type: Number, default: 0 } })
const emit = defineEmits(['changed', 'detail-closed'])
const auth = useAuthStore()
const $q = useQuasar()
const router = useRouter()
const initial = props.mine ? {} : discoveryState
const type = ref(initial.type ?? ITEM_TYPE.LOST)
const keyword = ref(initial.keyword ?? '')
const status = ref(initial.status ?? null)
const category = ref(initial.category ?? null)
const nearby = ref(initial.nearby ?? false)
const latitude = ref(initial.latitude ?? null)
const longitude = ref(initial.longitude ?? null)
const radiusKm = ref(initial.radiusKm ?? 5)
const items = ref([])
const page = ref(initial.page ?? 1)
const hasNext = ref(false)
const view = ref(initial.view ?? 'list')
const selectedId = ref(null)
const commentPage = ref(1)
const commentHasNext = ref(false)
const sendingComment = ref(false)
const commentUncertain = ref(false)
let pendingCommentId = null
let streamGeneration = 0
let retryAttempt = 0
let active = true
const loading = ref(false)
const failure = ref('')
const detail = ref(null)
const showDetail = ref(false)
const detailLoading = ref(false)
const detailError = ref('')
const comments = ref([])
const commentDraft = ref('')
const commentLoading = ref(false)
const commentFiles = ref([])
const editor = ref(null)
const busyIds = ref(new Set())
const filters = ref(false)
const report = ref(null)
const actionError = ref('')
const commentError = ref('')
const connectionWarning = ref('')
const targetComment = ref(null)
const inspectedId = ref(null)
const preview = ref(null)
const detailMap = ref(false)
const contact = ref(null)
const confirmDelete = ref(null)
const deleting = ref(false)
const filterCount = computed(
  () => Number(status.value != null) + Number(category.value != null) + Number(nearby.value),
)
const coverImages = computed(() => [
  ...new Set(
    [detail.value?.src, ...(detail.value?.images || []).map((image) => image.url)].filter(Boolean),
  ),
])
let detailRequest = 0
let commentRequest = 0
let sequence = 0
let timer
let streamController
let lastEventId = ''
let streamRetry
async function load() {
  const request = ++sequence
  if (props.mine && !auth.isLogin) {
    items.value = []
    loading.value = false
    return
  }
  loading.value = true
  failure.value = ''
  try {
    if (
      nearby.value &&
      (latitude.value == null ||
        latitude.value === '' ||
        longitude.value == null ||
        longitude.value === '')
    ) {
      failure.value = '请先选取位置或填写完整经纬度。'
      return
    }
    const data = await (props.mine ? apiGetMyItems : apiGetAllItems)(
      type.value,
      keyword.value || '',
      {
        status: status.value,
        category: category.value,
        latitude: nearby.value ? latitude.value : null,
        longitude: nearby.value ? longitude.value : null,
        radius_km: radiusKm.value,
        skip: (page.value - 1) * 20,
        limit: 21,
      },
    )
    if (request === sequence) {
      hasNext.value = data.length > 20
      items.value = data.slice(0, 20)
      if (!items.value.some((item) => item.id === selectedId.value)) selectedId.value = null
    }
  } catch (e) {
    if (request === sequence) failure.value = e.message
  } finally {
    if (request === sequence) loading.value = false
  }
}
async function inspect(item, commentId = null, action) {
  const request = ++detailRequest
  closeCommentStream()
  selectedId.value = item.id
  inspectedId.value = item.id
  commentPage.value = 1
  pendingCommentId = null
  commentUncertain.value = false
  commentDraft.value = ''
  commentFiles.value = []
  comments.value = []
  targetComment.value = commentId
  detailMap.value = false
  showDetail.value = true
  detail.value = null
  detailError.value = ''
  contact.value = null
  actionError.value = ''
  connectionWarning.value = ''
  detailLoading.value = true
  lastEventId = ''
  retryAttempt = 0
  try {
    const latest = await apiGetItemById(item.id)
    if (request !== detailRequest || !showDetail.value) return
    detail.value = latest
    await loadComments(item.id)
    if (request !== detailRequest || !showDetail.value) return
    connectCommentStream(item.id)
    if (action === 'report-item') report.value?.show('item', item.id)
    if (action === 'comment') {
      detailLoading.value = false
      await nextTick()
      document.getElementById(`sg-comment-draft-${props.mine}`)?.focus()
    }
  } catch (e) {
    if (request !== detailRequest) return
    detailError.value = e.message
    if (e.response?.status === 404) loadContact(request)
  } finally {
    if (request === detailRequest) detailLoading.value = false
  }
}
async function loadContact(request) {
  const result = await apiGetData('/moderation/contact').catch(() => null)
  if (request === detailRequest) contact.value = result
}
async function loadComments(itemId) {
  const request = ++commentRequest
  commentLoading.value = true
  commentError.value = ''
  try {
    const rows = await apiGetComments(itemId, { skip: (commentPage.value - 1) * 20, limit: 21 })
    if (detail.value?.id !== itemId || request !== commentRequest) return
    commentHasNext.value = rows.length > 20
    comments.value = rows.slice(0, 20)
  } catch (e) {
    if (request === commentRequest) commentError.value = e.message
  } finally {
    if (request === commentRequest) commentLoading.value = false
  }
}
function loginFor(action, item) {
  router.push({
    path: '/login-page',
    query: {
      action,
      ...(props.mine ? { tab: 'Mine' } : {}),
      ...(item ? { item } : {}),
    },
  })
}
function openReport(type, id) {
  if (!auth.isLogin) return loginFor(type === 'item' ? 'report-item' : 'details', detail.value.id)
  report.value?.show(type, id)
}
async function submitComment() {
  if (!auth.isLogin) return loginFor('comment', detail.value?.id)
  if (
    sendingComment.value ||
    commentUncertain.value ||
    (!commentDraft.value.trim() && !commentFiles.value.length)
  )
    return
  sendingComment.value = true
  actionError.value = ''
  let writeConfirmed = false
  try {
    if (!pendingCommentId) {
      const created = await apiPostComment(detail.value.id, { content: commentDraft.value.trim() })
      pendingCommentId = created[0].id
    }
    while (commentFiles.value.length) {
      await apiAddCommentImage(pendingCommentId, commentFiles.value[0])
      commentFiles.value.shift()
    }
    pendingCommentId = null
    writeConfirmed = true
    commentDraft.value = ''
    commentPage.value = 1
    await loadComments(detail.value.id)
    await syncComments(detail.value.id)
    if (detail.value) $q.notify({ type: 'positive', message: '留言已发出' })
  } catch (e) {
    if (writeConfirmed) {
      actionError.value = '留言已发出，暂时无法刷新列表。'
    } else if (!e.response || e.response.status >= 500) {
      commentUncertain.value = true
      actionError.value = pendingCommentId
        ? '留言已发出，最后一张图片的上传结果待确认。请重新打开详情后核对。'
        : '留言发送结果待确认。请重新打开详情核对，避免重复发送。'
    } else {
      actionError.value = pendingCommentId
        ? `留言已发出。还有 ${commentFiles.value.length} 张图片待上传。${e.message}`
        : e.message
    }
  } finally {
    sendingComment.value = false
  }
}
function chooseCommentFiles(event) {
  const files = [...event.target.files]
  const formats = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
  if (
    files.length > 3 ||
    files.some((file) => !formats.includes(file.type) || file.size > 5 * 1024 * 1024)
  ) {
    actionError.value = '请选择最多 3 张 JPEG、PNG、WebP 或 GIF 图片，每张不超过 5 MB。'
    event.target.value = ''
    return
  }
  actionError.value = ''
  commentFiles.value = files
}
async function deleteComment(comment) {
  try {
    await apiDeleteComment(comment.id)
    comments.value = comments.value.filter((c) => c.id !== comment.id)
    detail.value.comment_count = (await apiGetItemById(detail.value.id)).comment_count
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  }
}
async function setStatus(status) {
  try {
    const itemId = detail.value.id
    const updated = await apiUpdateItemStatus(itemId, status)
    if (detail.value?.id === itemId) detail.value = updated
    await load()
    $q.notify({ type: 'positive', message: '处理状态已更新' })
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  }
}
function closeCommentStream() {
  streamGeneration++
  streamController?.abort()
  streamController = null
  clearTimeout(streamRetry)
}
async function syncComments(itemId) {
  if (detail.value?.id !== itemId) return
  const request = detailRequest
  try {
    const latest = await apiGetItemById(itemId)
    if (request !== detailRequest || detail.value?.id !== itemId) return
    detail.value = latest
    await loadComments(itemId)
  } catch (e) {
    if (request !== detailRequest) return
    if (e.response?.status !== 404) throw e
    detail.value = null
    comments.value = []
    detailError.value = '线索已删除或不可见。'
    closeCommentStream()
    loadContact(request)
    load()
  }
}
async function connectCommentStream(itemId) {
  closeCommentStream()
  if (!active || document.hidden || !showDetail.value) return
  const generation = streamGeneration
  const controller = new AbortController()
  streamController = controller
  try {
    let first = true
    await readEventStream(`${auth.baseUrl.replace(/\/$/, '')}/comments/stream/${itemId}`, {
      headers: {
        ...(lastEventId ? { 'Last-Event-ID': lastEventId } : {}),
        ...(auth.token ? { Authorization: auth.token } : {}),
      },
      signal: controller.signal,
      async onEvent(topic, id) {
        if (controller.signal.aborted) return
        retryAttempt = 0
        connectionWarning.value = ''
        if (first || (topic !== 'cursor' && id !== lastEventId)) await syncComments(itemId)
        first = false
        if (!controller.signal.aborted && id) lastEventId = id
      },
    })
  } catch (e) {
    if (e.name === 'AbortError') return
    if (e.status === 404) {
      await syncComments(itemId).catch(() => {})
      return
    }
    if (generation === streamGeneration) connectionWarning.value = '实时连接中断，正在重连。'
  }
  if (generation === streamGeneration && active && showDetail.value && !document.hidden) {
    streamRetry = setTimeout(
      () => connectCommentStream(itemId),
      Math.min(30000, 1000 * 2 ** Math.min(retryAttempt++, 5)),
    )
  }
}
async function star(item) {
  if (!auth.isLogin) return router.push('/login-page')
  if (busyIds.value.has(item.id)) return
  busyIds.value.add(item.id)
  try {
    Object.assign(item, await apiAddItemStar(item.id))
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  } finally {
    busyIds.value.delete(item.id)
  }
}
async function edit(item) {
  try {
    editor.value.open(await apiGetItemById(item.id))
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  }
}
async function removeConfirmed() {
  if (deleting.value || !confirmDelete.value) return
  deleting.value = true
  const { row, type } = confirmDelete.value
  try {
    if (type === 'item') {
      await apiDeleteItem(row.id)
      await changed()
      $q.notify({ type: 'positive', message: '线索已删除' })
    } else {
      await deleteComment(row)
    }
    confirmDelete.value = null
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  } finally {
    deleting.value = false
  }
}
async function changed() {
  emit('changed')
  await load()
  try {
    await apiGetMine()
  } catch {
    /* 资料统计可在个人页重试。 */
  }
}
function openNew() {
  if (!auth.isLogin) return loginFor('publish')
  editor.value.open({ type: type.value })
}
function clearFilters() {
  keyword.value = ''
  status.value = null
  category.value = null
  nearby.value = false
}
defineExpose({ openNew, inspect })
watch(page, load)
watch(commentPage, () => {
  if (detail.value) loadComments(detail.value.id)
})
watch([keyword, type, status, category, nearby, latitude, longitude, radiusKm], () => {
  clearTimeout(timer)
  sequence++
  page.value = 1
  timer = setTimeout(load, 300)
})
watch(() => props.revision, load)
watch(
  () => auth.isLogin,
  () => {
    showDetail.value = false
    editor.value?.close()
    load()
  },
)
function visibilityChanged() {
  if (document.hidden) closeCommentStream()
  else if (showDetail.value && detail.value) connectCommentStream(detail.value.id)
}
document.addEventListener('visibilitychange', visibilityChanged)
watch(showDetail, (open) => {
  if (!open) {
    detailRequest++
    commentRequest++
    closeCommentStream()
  }
})
watch([targetComment, comments, detailLoading], async ([id, rows, isLoading]) => {
  if (!id || isLoading || !rows.some((row) => row.id === id)) return
  await nextTick()
  document.getElementById(`sg-comment-${id}-${props.mine}`)?.focus()
})
onActivated(() => {
  active = true
  load()
  if (showDetail.value && detail.value) connectCommentStream(detail.value.id)
})
onDeactivated(() => {
  active = false
  closeCommentStream()
})
onUnmounted(() => {
  if (!props.mine)
    Object.assign(discoveryState, {
      type: type.value,
      keyword: keyword.value,
      status: status.value,
      category: category.value,
      nearby: nearby.value,
      latitude: latitude.value,
      longitude: longitude.value,
      radiusKm: radiusKm.value,
      page: page.value,
      view: view.value,
    })
  document.removeEventListener('visibilitychange', visibilityChanged)
  clearTimeout(timer)
  sequence++
  closeCommentStream()
})
function pickLocation(point) {
  latitude.value = point.latitude
  longitude.value = point.longitude
  nearby.value = true
}
</script>
<template>
  <div class="sg-page">
    <section class="sg-query" aria-label="查找线索">
      <h1 class="sg-title">{{ mine ? '我的发布' : '发现线索' }}</h1>
      <q-input v-model="keyword" outlined clearable type="search" label="搜索物品、地点或描述">
        <template #prepend><q-icon name="search" aria-hidden="true" /></template>
      </q-input>
      <div class="sg-query-actions">
        <q-btn-toggle v-model="type" :options="ITEM_OPTIONS" toggle-color="primary" />
        <q-btn
          flat
          icon="filter_list"
          :label="filterCount ? `筛选（${filterCount}）` : '筛选'"
          @click="filters = true"
        />
        <q-btn
          flat
          :icon="view === 'map' ? 'list' : 'map'"
          :label="view === 'map' ? '列表' : '地图'"
          :aria-pressed="view === 'map'"
          @click="view = view === 'map' ? 'list' : 'map'"
        />
        <q-btn class="sg-publish" color="primary" icon="add" label="发布线索" @click="openNew" />
      </div>
    </section>
    <q-dialog v-model="filters" :position="$q.screen.lt.sm ? 'bottom' : 'standard'">
      <q-card class="sg-theme sg-dialog sg-panel">
        <q-card-section class="row items-center">
          <h2 class="sg-title">筛选线索</h2>
          <q-space />
          <q-btn flat round icon="close" aria-label="关闭筛选" v-close-popup />
        </q-card-section>
        <q-card-section>
          <div class="sg-filters">
            <q-select
              v-model="status"
              clearable
              dense
              outlined
              popup-content-class="sg-theme sg-menu"
              label="处理状态"
              :options="[
                { label: '未处理', value: 0 },
                { label: '处理中', value: 1 },
                { label: '已解决', value: 2 },
              ]"
              emit-value
              map-options
              style="min-width: 140px"
            />
            <q-select
              v-model="category"
              clearable
              dense
              outlined
              popup-content-class="sg-theme sg-menu"
              label="物品类别"
              :options="CATEGORY_OPTIONS"
              emit-value
              map-options
              style="min-width: 150px"
            />
            <q-toggle v-model="nearby" label="附近" />
            <template v-if="nearby"
              ><q-input
                v-model.number="latitude"
                dense
                outlined
                type="number"
                label="纬度"
                style="width: 130px" /><q-input
                v-model.number="longitude"
                dense
                outlined
                type="number"
                label="经度"
                style="width: 130px" /><q-input
                v-model.number="radiusKm"
                dense
                outlined
                type="number"
                label="半径 km"
                style="width: 110px"
            /></template>
          </div>
        </q-card-section>
        <q-card-actions align="right">
          <q-btn flat label="清空筛选" @click="clearFilters" />
          <q-btn color="primary" label="查看结果" v-close-popup />
        </q-card-actions>
      </q-card>
    </q-dialog>
    <div class="sg-results" :class="{ 'sg-results--map': view === 'map' }">
      <div class="sg-results-list">
        <div v-if="loading && !items.length" class="q-pa-lg text-center" role="status">
          <q-spinner color="primary" size="32px" />
          <div>正在加载线索…</div>
        </div>
        <q-banner v-if="failure" class="sg-error q-mb-md" role="alert"
          >{{ failure }}<template #action><q-btn flat label="重试" @click="load" /></template
        ></q-banner>
        <div v-if="!loading && !failure && !items.length" class="sg-empty q-pa-lg text-center">
          <p>{{ keyword || filterCount ? '没有符合条件的线索' : '暂无线索' }}</p>
          <q-btn
            v-if="keyword || filterCount"
            flat
            color="primary"
            label="清空筛选"
            @click="clearFilters"
          />
          <q-btn v-else flat color="primary" label="发布线索" @click="openNew" />
        </div>
        <p v-if="items.length" class="sg-meta sg-awaited" role="status">
          {{
            loading
              ? '正在更新…'
              : `本页 ${items.length} 条${type === ITEM_TYPE.LOST ? '寻物' : '招领'}线索`
          }}
        </p>
        <div class="sg-results-grid">
          <q-card
            v-for="item in items"
            :key="item.id"
            class="sg-clue"
            :class="{ 'sg-selected': selectedId === item.id }"
          >
            <div class="sg-clue-body">
              <q-card-section class="sg-clue-content">
                <span
                  class="sg-type"
                  :class="item.type === ITEM_TYPE.LOST ? 'sg-type--lost' : 'sg-type--found'"
                  >{{ item.type === ITEM_TYPE.LOST ? '寻物' : '招领' }}</span
                >
                <h2 class="sg-clue-name">{{ item.title }}</h2>
                <div class="text-grey-8 ellipsis-2-lines">{{ item.description || '暂无描述' }}</div>
                <div class="text-caption">
                  {{ item.location_text || '地点未填写' }}
                  <span v-if="item.distance_km != null">· {{ item.distance_km }} km</span>
                </div>
                <div class="text-caption">
                  {{
                    ['未处理', '处理中', item.type === 0 ? '已找回' : '已认领'][item.status || 0]
                  }}
                  · {{ categoryLabel(item.category) }}
                </div>
                <div class="text-caption q-mt-sm">
                  {{ item.owner?.name || '用户' }} · {{ auth.getTimeStamp(item.modify_time) }}
                </div>
                <div class="text-caption text-grey-7">留言 {{ item.comment_count || 0 }} 条</div>
              </q-card-section>
              <div class="sg-clue-visual">
                <q-img
                  v-if="item.src"
                  class="sg-clue-image"
                  loading="lazy"
                  :src="auth.getFullUrlPath(item.src)"
                  :ratio="4 / 3"
                  :alt="item.title || '物品封面'"
                  ><template #error
                    ><div class="absolute-full flex flex-center bg-grey-3 text-grey-8">
                      图片加载失败
                    </div></template
                  ></q-img
                >
                <div v-else class="sg-no-image sg-clue-image">
                  <q-icon name="image" size="24px" />
                  <div>暂无封面</div>
                </div>
              </div>
            </div>
            <q-card-actions>
              <q-btn flat color="primary" label="查看详情" @click="inspect(item)" />
              <q-btn
                flat
                icon="thumb_up"
                :label="String(item.star || 0)"
                :loading="busyIds.has(item.id)"
                aria-label="点赞线索"
                @click="star(item)"
              />
              <template v-if="mine && auth.isAuthor(item.owner_id)"
                ><q-btn flat round icon="edit" aria-label="编辑线索" @click="edit(item)" /><q-btn
                  flat
                  round
                  color="negative"
                  icon="delete"
                  aria-label="删除线索"
                  @click="confirmDelete = { row: item, type: 'item' }"
              /></template>
            </q-card-actions>
          </q-card>
        </div>
        <div v-if="page > 1 || hasNext" class="row justify-center items-center q-gutter-sm q-my-md">
          <q-btn outline label="上一页" :disable="page === 1 || loading" @click="page--" /><span
            >第 {{ page }} 页</span
          ><q-btn outline label="下一页" :disable="!hasNext || loading" @click="page++" />
        </div>
      </div>
      <ItemMap03
        v-if="view === 'map'"
        selectable
        :items="items"
        :latitude="latitude"
        :longitude="longitude"
        :selected-id="selectedId"
        @select="inspect"
        @pick="pickLocation"
      />
    </div>
    <ReportDialog03 ref="report" />
    <q-dialog
      :model-value="!!confirmDelete"
      :persistent="deleting"
      @update:model-value="
        (open) => {
          if (!open) confirmDelete = null
        }
      "
    >
      <q-card v-if="confirmDelete" class="sg-theme sg-dialog sg-panel">
        <q-card-section
          ><h2 class="sg-title">
            删除{{ confirmDelete.type === 'item' ? '线索' : '留言' }}
          </h2></q-card-section
        >
        <q-card-section
          >{{
            confirmDelete.type === 'item'
              ? `“${confirmDelete.row.title}”及所属留言将被删除。`
              : '这条留言将被删除。'
          }}删除后无法恢复。</q-card-section
        >
        <q-card-actions align="right">
          <q-btn flat autofocus label="取消" :disable="deleting" v-close-popup />
          <q-btn
            color="negative"
            :label="confirmDelete.type === 'item' ? '删除线索' : '删除留言'"
            :loading="deleting"
            @click="removeConfirmed"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
    <ItemEditor03 ref="editor" @saved="changed" />
    <q-dialog v-model="showDetail" :persistent="sendingComment" @hide="emit('detail-closed')"
      ><q-card class="sg-theme sg-dialog sg-detail"
        ><q-card-section class="row items-center"
          ><h2 class="sg-title">{{ detail?.title || '线索详情' }}</h2>
          <q-space />
          <q-btn
            v-if="detail && !auth.isAuthor(detail.owner_id)"
            flat
            round
            icon="more_horiz"
            aria-label="线索操作"
          >
            <q-menu class="sg-theme sg-menu"
              ><q-list>
                <q-item clickable v-close-popup @click="openReport('item', detail.id)"
                  ><q-item-section>举报线索</q-item-section></q-item
                >
              </q-list></q-menu
            > </q-btn
          ><q-btn
            flat
            round
            icon="close"
            aria-label="关闭详情"
            :disable="sendingComment"
            v-close-popup /></q-card-section
        ><q-card-section v-if="detailLoading" role="status">正在加载…</q-card-section
        ><q-card-section v-else-if="detailError" role="alert">
          <div>{{ detailError }}</div>
          <p v-if="contact">
            {{ contact.message }}
            <a v-if="contact.email" :href="`mailto:${contact.email}`">{{ contact.email }}</a>
          </p>
          <q-btn v-else flat label="重试" @click="inspect({ id: inspectedId })" />
        </q-card-section>
        <q-card-section v-else-if="detail" class="q-gutter-sm">
          <span
            class="sg-type"
            :class="detail.type === ITEM_TYPE.LOST ? 'sg-type--lost' : 'sg-type--found'"
            >{{ detail.type === ITEM_TYPE.LOST ? '寻物' : '招领' }}</span
          >
          <div class="sg-meta">
            {{ detail.owner?.name }} · 更新于 {{ auth.getTimeStamp(detail.modify_time) }}
          </div>
          <div v-if="coverImages.length" class="sg-gallery">
            <button
              v-for="(image, index) in coverImages"
              :key="image"
              type="button"
              class="sg-photo-button"
              :aria-label="`查看图片 ${index + 1}`"
              @click="preview = image"
            >
              <q-img
                class="sg-photo"
                :src="auth.getFullUrlPath(image)"
                :alt="detail.title"
                :ratio="16 / 9"
                loading="lazy"
              >
                <template #error
                  ><div class="absolute-full flex flex-center sg-note">图片加载失败</div></template
                >
              </q-img>
            </button>
          </div>
          <p v-if="detail.description">{{ detail.description }}</p>
          <div v-if="detail.location_text" class="text-caption">
            地点：{{ detail.location_text }}
          </div>
          <q-btn
            v-if="detail.latitude != null && detail.longitude != null"
            flat
            icon="map"
            :label="detailMap ? '收起地图' : '查看地点地图'"
            @click="detailMap = !detailMap"
          />
          <ItemMap03
            v-if="detailMap"
            :items="[detail]"
            :latitude="detail.latitude"
            :longitude="detail.longitude"
          />
          <div class="row q-gutter-xs">
            <q-badge color="primary">{{ categoryLabel(detail.category) }}</q-badge
            ><q-badge>{{
              ['未处理', '处理中', detail.type === 0 ? '已找回' : '已认领'][detail.status || 0]
            }}</q-badge>
          </div>
          <div v-if="mine && auth.isAuthor(detail.owner_id)" class="row q-gutter-sm">
            <q-btn
              v-for="(label, status) in ['未处理', '处理中', '已解决']"
              :key="status"
              dense
              outline
              :label="label"
              @click="setStatus(status)"
            />
          </div>
          <div style="white-space: pre-wrap; overflow-wrap: anywhere">
            {{ detail.content || '暂无详细内容' }}
          </div>
          <q-separator />
          <div class="text-subtitle1">留言（{{ detail.comment_count || 0 }}）</div>
          <div v-if="connectionWarning" class="sg-warning q-pa-sm" role="status">
            {{ connectionWarning }}
          </div>
          <div v-if="commentLoading" role="status">正在加载留言…</div>
          <q-banner v-if="commentError" class="sg-error" role="alert"
            >{{ commentError }}
            <template #action
              ><q-btn flat label="重试" @click="loadComments(detail.id)"
            /></template>
          </q-banner>
          <p
            v-if="targetComment && !comments.some((comment) => comment.id === targetComment)"
            class="sg-meta"
          >
            已打开线索，当前页暂时无法定位这条留言。
          </p>
          <q-card
            v-for="comment in comments"
            :id="`sg-comment-${comment.id}-${mine}`"
            :key="comment.id"
            tabindex="-1"
            flat
            bordered
            class="q-mb-sm"
            ><q-card-section
              ><div>{{ comment.content }}</div>
              <div class="row q-gutter-sm q-mt-sm">
                <button
                  v-for="image in comment.images || []"
                  :key="image.id"
                  type="button"
                  class="sg-photo-button sg-comment-photo"
                  aria-label="查看留言图片"
                  @click="preview = image.url"
                >
                  <q-img
                    :src="auth.getFullUrlPath(image.url)"
                    alt="留言图片"
                    ratio="1"
                    loading="lazy"
                  />
                </button>
              </div>
              <div class="text-caption text-grey">
                {{ comment.owner?.name }} · {{ auth.getTimeStamp(comment.create_time) }}
              </div></q-card-section
            ><q-card-actions>
              <q-btn
                v-if="auth.isAuthor(comment.owner_id)"
                flat
                color="negative"
                label="删除留言"
                @click="confirmDelete = { row: comment, type: 'comment' }"
              />
              <q-btn v-else flat round icon="more_horiz" aria-label="留言操作">
                <q-menu class="sg-theme sg-menu"
                  ><q-list>
                    <q-item clickable v-close-popup @click="openReport('comment', comment.id)"
                      ><q-item-section>举报留言</q-item-section></q-item
                    >
                  </q-list></q-menu
                >
              </q-btn>
            </q-card-actions>
            ></q-card
          >
          <div class="row items-center q-gutter-sm">
            <q-btn
              flat
              label="上一页留言"
              :disable="commentPage === 1 || commentLoading"
              @click="commentPage--"
            /><span>第 {{ commentPage }} 页</span
            ><q-btn
              flat
              label="下一页留言"
              :disable="!commentHasNext || commentLoading"
              @click="commentPage++"
            />
          </div>
          <q-input
            v-if="auth.isLogin"
            v-model="commentDraft"
            :id="`sg-comment-draft-${mine}`"
            outlined
            type="textarea"
            label="写留言"
            maxlength="1000"
            :disable="sendingComment || !!pendingCommentId"
          />
          <label v-if="auth.isLogin" class="block"
            >留言图片（最多 3 张）<input
              type="file"
              multiple
              accept="image/*"
              :disabled="sendingComment"
              @change="chooseCommentFiles"
          /></label>
          <div v-if="commentFiles.length" class="text-caption">
            已选 {{ commentFiles.length }} 张图片
          </div>
          <q-banner v-if="actionError" class="sg-warning" role="alert">{{ actionError }}</q-banner>
          <q-btn
            color="primary"
            v-if="auth.isLogin"
            :label="pendingCommentId ? '重试上传图片' : '发送留言'"
            :loading="sendingComment"
            :disable="commentUncertain || (!commentDraft.trim() && !commentFiles.length)"
            @click="submitComment"
          />
          <q-btn
            v-else
            color="primary"
            label="登录后写留言"
            @click="loginFor('comment', detail.id)"
          /> </q-card-section></q-card
    ></q-dialog>
    <q-dialog
      :model-value="!!preview"
      @update:model-value="
        (open) => {
          if (!open) preview = null
        }
      "
    >
      <q-card v-if="preview" class="sg-theme sg-dialog sg-detail">
        <q-card-actions align="right"
          ><q-btn flat round icon="close" aria-label="关闭图片预览" v-close-popup
        /></q-card-actions>
        <q-img
          :src="auth.getFullUrlPath(preview)"
          alt="图片预览"
          fit="contain"
          style="height: min(72vh, 680px)"
        />
      </q-card>
    </q-dialog>
  </div>
</template>
