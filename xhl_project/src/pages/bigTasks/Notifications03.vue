<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useAuthStore } from '@/stores/authStore'
import { apiGetData, apiPostData } from '@/components/apis/webApi'
import { readEventStream } from './eventStream'

defineOptions({ name: 'CommunityNotifications03' })

const emit = defineEmits(['open-item'])
const auth = useAuthStore()
const unread = ref(null)
const open = ref(false)
const rows = ref([])
const more = ref(false)
const busy = ref(false)
const marking = ref(false)
const error = ref('')
let controller
let retry
let cursor
let attempt = 0
let generation = 0
let dirty = false

function stop() {
  controller?.abort()
  clearTimeout(retry)
}

async function refresh(append = false) {
  if (busy.value) {
    dirty = true
    return
  }
  if (!auth.isLogin) return
  const request = generation
  busy.value = true
  error.value = ''
  try {
    const page = await apiGetData('/notifications/', {
      params: {
        skip: append ? rows.value.length : 0,
        limit: append ? 20 : Math.min(100, Math.max(20, rows.value.length)),
      },
    })
    if (request !== generation) return
    if (append) {
      const known = new Set(rows.value.map((row) => row.id))
      rows.value.push(...page.items.filter((row) => !known.has(row.id)))
    } else rows.value = page.items
    more.value = page.has_more
    unread.value = page.unread_count
  } catch (e) {
    if (request === generation) error.value = e.message
  } finally {
    if (request === generation) {
      busy.value = false
      if (dirty) {
        dirty = false
        if (open.value) refresh()
      }
    }
  }
}

async function count() {
  const request = generation
  try {
    const result = await apiGetData('/notifications/unread-count')
    if (request === generation) unread.value = result.unread_count
  } catch (e) {
    if (request === generation && open.value) error.value = e.message
  }
}

async function connect() {
  stop()
  if (!auth.isLogin || document.hidden) return
  const active = new AbortController()
  controller = active
  await count()
  if (active.signal.aborted) return
  let initial = !cursor
  try {
    await readEventStream(`${auth.baseUrl.replace(/\/$/, '')}/notifications/stream`, {
      signal: active.signal,
      headers: { Authorization: auth.token, ...(cursor ? { 'Last-Event-ID': cursor } : {}) },
      async onEvent(topic, id) {
        if (active.signal.aborted) return
        cursor = id || cursor
        attempt = 0
        if (initial || ['notification.changed', 'resync_required'].includes(topic)) {
          initial = false
          if (open.value) await refresh()
          else await count()
        }
      },
    })
  } catch (e) {
    if (e.status === 401 || e.status === 403) return
  }
  if (!active.signal.aborted && auth.isLogin && !document.hidden)
    retry = setTimeout(connect, Math.min(30000, 1000 * 2 ** Math.min(attempt++, 5)))
}

async function mark(row, visit = false) {
  if (marking.value) return
  const request = generation
  marking.value = true
  error.value = ''
  try {
    if (!row || !row.read_at) {
      const path = row ? `${row.id}/read` : 'read-all'
      const result = await apiPostData(`/notifications/${path}`)
      if (request !== generation) return
      unread.value = result.unread_count
      await refresh()
    }
    if (request === generation && visit && row.available && row.item_id) {
      open.value = false
      emit('open-item', { id: row.item_id }, row.comment_id)
    }
  } catch (e) {
    if (request === generation) error.value = e.message
  } finally {
    if (request === generation) marking.value = false
  }
}

function visibility() {
  if (document.hidden) stop()
  else connect()
}

function showNotifications() {
  open.value = true
  refresh()
}

watch(
  () => [auth.isLogin, auth.token],
  () => {
    generation++
    cursor = null
    attempt = 0
    unread.value = null
    rows.value = []
    open.value = false
    busy.value = false
    marking.value = false
    dirty = false
    connect()
  },
  { immediate: true },
)
onMounted(() => document.addEventListener('visibilitychange', visibility))
onUnmounted(() => {
  generation++
  stop()
  document.removeEventListener('visibilitychange', visibility)
})
</script>

<template>
  <q-btn
    v-if="auth.isLogin"
    flat
    round
    icon="notifications"
    :aria-label="unread ? `通知，${unread} 条未读` : '通知'"
    @click="showNotifications"
  >
    <q-badge v-if="unread" floating color="negative">{{ unread > 99 ? '99+' : unread }}</q-badge>
  </q-btn>
  <q-dialog v-model="open" position="right" :maximized="$q.screen.lt.sm">
    <q-card class="sg-theme sg-dialog sg-panel">
      <q-card-section class="row items-center">
        <h2 class="sg-title">通知</h2>
        <q-space />
        <q-btn flat round icon="close" aria-label="关闭通知" v-close-popup />
      </q-card-section>
      <q-separator />
      <q-card-section>
        <div class="row items-center justify-between">
          <span v-if="unread !== null" class="sg-meta">{{ unread }} 条未读</span>
          <q-btn
            flat
            label="全部标为已读"
            :disable="!unread"
            :loading="marking"
            @click="mark(null)"
          />
        </div>
        <q-banner v-if="error" class="sg-error" role="alert">
          {{ error }}
          <template #action><q-btn flat label="重试" @click="refresh()" /></template>
        </q-banner>
        <p v-if="busy && !rows.length" role="status">正在加载通知…</p>
        <p v-else-if="!error && !rows.length">暂无通知</p>
        <article v-for="row in rows" :key="row.id" class="sg-row">
          <div>
            <strong>{{ row.title }}</strong> <span v-if="!row.read_at" class="sg-meta">未读</span>
          </div>
          <div class="sg-meta">{{ auth.getTimeStamp(row.created_at) }}</div>
          <div v-if="row.item_title">{{ row.item_title }}</div>
          <p v-if="row.body">{{ row.body }}</p>
          <div class="row">
            <q-btn
              v-if="row.available && row.item_id"
              flat
              color="primary"
              label="查看线索"
              :disable="marking"
              @click="mark(row, true)"
            />
            <q-btn
              v-if="!row.read_at"
              flat
              label="标为已读"
              :disable="marking"
              @click="mark(row)"
            />
          </div>
        </article>
        <q-btn v-if="more" flat label="加载更多" :loading="busy" @click="refresh(true)" />
      </q-card-section>
    </q-card>
  </q-dialog>
</template>
