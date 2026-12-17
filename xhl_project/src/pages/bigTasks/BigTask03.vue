<script setup>
import { nextTick, onMounted, ref, watch } from 'vue'
import { useQuasar } from 'quasar'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/authStore'
import { apiDeleteData, apiGetData, apiGetMine, apiLogout } from '@/components/apis/webApi'
import Admin03 from './Admin03.vue'
import Notifications03 from './Notifications03.vue'
import { themePreference } from './theme'
import ItemFeed03 from './ItemFeed03.vue'
import ItemMap03 from './ItemMap03.vue'
import MyInfo03 from './MyInfo03.vue'
import { apiMatchFeedback, apiMatchItems } from '@/components/apis/webApi'
const tab = ref('All')
const listRevision = ref(0)
const mineFeed = ref(null)
const allFeed = ref(null)
const router = useRouter()
const route = useRoute()
const $q = useQuasar()
const auth = useAuthStore()
const matchDialog = ref(false)
const matchForm = ref(true)
const matchDescription = ref('')
const matchType = ref(0)
const matchResults = ref(null)
const matching = ref(false)
const matchImages = ref([])
const matchLatitude = ref(null),
  matchLongitude = ref(null),
  matchRadius = ref(5)
const matchLocation = ref(false)
const adminAllowed = ref(false)
const adminOpen = ref(false)
const backToMatch = ref(false)
const detailOrigin = ref('All')
const matchReturnCandidate = ref(null)
const feedbackValues = ref({})
const feedbackBusy = ref(new Set())
const matchError = ref('')
const themeOptions = [
  { label: '跟随系统', value: 'system' },
  { label: '浅色', value: 'light' },
  { label: '深色', value: 'dark' },
]
const navigation = [
  { name: 'All', icon: 'list', label: '发现' },
  { name: 'Mine', icon: 'assignment', label: '我的发布' },
  { name: 'Info', icon: 'person', label: '个人中心' },
]
onMounted(async () => {
  if (!auth.token) {
    auth.setLogout()
    return
  }
  try {
    await apiGetMine()
    auth.setLogin(true)
    if (route.query.action === 'publish') {
      await nextTick()
      await (route.query.tab === 'Mine' ? openMinePublish() : allFeed.value?.openNew())
    } else if (route.query.action === 'match') {
      matchDialog.value = true
    } else if (route.query.tab === 'Mine') tab.value = 'Mine'
    if (typeof route.query.item === 'string' && /^\d+$/.test(route.query.item)) {
      await openItem({ id: Number(route.query.item) }, null, route.query.action)
    }
    if (route.query.action || route.query.item || route.query.tab)
      await router.replace('/big-task03')
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  }
})
watch(
  () => auth.isLogin,
  (loggedIn) => {
    adminAllowed.value = false
    adminOpen.value = false
    if (!loggedIn) {
      tab.value = 'All'
      matchDialog.value = false
      matchResults.value = null
      matchDescription.value = ''
      matchImages.value = []
      feedbackValues.value = {}
      return
    }
    const token = auth.token
    apiGetData('/admin/access')
      .then((result) => {
        if (auth.token === token) adminAllowed.value = result.allowed
      })
      .catch(() => {})
  },
  { immediate: true },
)
watch(tab, (value) => {
  if (value === 'Mine' && !auth.isLogin) {
    tab.value = 'All'
    onLogin({ tab: 'Mine' })
  }
})
function onLogin(query = {}) {
  router.push({ path: '/login-page', query })
}
function openMatch() {
  if (!auth.isLogin) onLogin({ action: 'match' })
  else matchDialog.value = true
}
async function onLogout() {
  try {
    await apiLogout()
  } catch {
    auth.setLogout()
  }
  tab.value = 'All'
  $q.notify({ type: 'positive', message: '已退出登录' })
}
async function openMinePublish() {
  tab.value = 'Mine'
  await nextTick()
  mineFeed.value?.openNew()
}
function refreshProfile() {
  listRevision.value++
}
async function runMatch() {
  if (!auth.isLogin) return onLogin({ action: 'match' })
  if (matching.value || !matchDescription.value.trim()) return
  const token = auth.token
  matching.value = true
  matchError.value = ''
  try {
    const form = new FormData()
    form.append('query_type', matchType.value)
    form.append('description', matchDescription.value.trim())
    if (matchLocation.value && matchLatitude.value != null && matchLongitude.value != null) {
      form.append('latitude', matchLatitude.value)
      form.append('longitude', matchLongitude.value)
      form.append('radius_km', matchRadius.value)
    }
    for (const file of matchImages.value) form.append('images', file)
    const result = await apiMatchItems(form)
    if (auth.token !== token) return
    matchResults.value = result
    feedbackValues.value = {}
    matchForm.value = false
  } catch (e) {
    if (auth.token === token) matchError.value = e.message
  } finally {
    matching.value = false
  }
}
function chooseMatchImages(event) {
  const files = [...event.target.files]
  if (
    files.length > 3 ||
    files.some(
      (file) =>
        !['image/jpeg', 'image/png', 'image/webp', 'image/gif'].includes(file.type) ||
        file.size > 5 * 1024 * 1024,
    )
  ) {
    $q.notify({ type: 'negative', message: '最多选择 3 张图片，每张不超过 5 MB' })
    event.target.value = ''
    return
  }
  matchImages.value = files
}
async function openItem(item, commentId, action) {
  detailOrigin.value = tab.value
  tab.value = 'All'
  await nextTick()
  allFeed.value?.inspect(item, commentId, action)
}
function openCandidate(candidate) {
  backToMatch.value = true
  matchReturnCandidate.value = candidate.candidate_id
  matchDialog.value = false
  openItem(candidate.item)
}
function detailClosed() {
  tab.value = detailOrigin.value
  detailOrigin.value = 'All'
  if (!backToMatch.value) return
  backToMatch.value = false
  matchDialog.value = true
}
function focusMatchCandidate() {
  if (!matchReturnCandidate.value) return
  const target = document.getElementById(`sg-match-${matchReturnCandidate.value}`)
  target?.focus()
  matchReturnCandidate.value = null
}
async function feedback(candidate, value) {
  const session = matchResults.value.session_id
  const id = candidate.candidate_id
  if (feedbackBusy.value.has(id)) return
  feedbackBusy.value.add(id)
  try {
    if (value) await apiMatchFeedback(session, { candidate_id: id, feedback: value })
    else await apiDeleteData(`/matches/${session}/feedback/${id}`)
    if (matchResults.value?.session_id === session) feedbackValues.value[id] = value
  } catch (e) {
    $q.notify({ type: 'negative', message: e.message })
  } finally {
    feedbackBusy.value.delete(id)
  }
}
function pickMatchLocation(point) {
  matchLatitude.value = point.latitude
  matchLongitude.value = point.longitude
}
</script>
<template>
  <q-layout view="hHh lpR fFf" class="sg-theme sg-layout">
    <q-header class="sg-top">
      <q-toolbar class="sg-toolbar">
        <span class="sg-brand"><q-icon name="search" aria-hidden="true" />拾光</span>
        <q-tabs v-model="tab" class="sg-nav sg-desktop-nav" align="left">
          <q-tab
            v-for="entry in navigation"
            :key="entry.name"
            :name="entry.name"
            :label="entry.name === 'All' ? '发现线索' : entry.label"
          />
        </q-tabs>
        <q-space />
        <div class="sg-header-actions">
          <q-btn flat icon="find_in_page" label="智能找物" @click="openMatch" />
          <Notifications03 @open-item="openItem" />
          <q-btn v-if="!auth.isLogin" flat label="登录" @click="onLogin()" />
          <q-btn v-else flat round icon="person" aria-label="账号菜单">
            <q-menu class="sg-theme sg-menu" anchor="bottom right" self="top right">
              <q-list style="min-width: 160px">
                <q-item
                  ><q-item-section>{{ auth.name || auth.email }}</q-item-section></q-item
                >
                <q-item clickable v-close-popup @click="tab = 'Info'"
                  ><q-item-section>个人中心</q-item-section></q-item
                >
                <q-item v-if="adminAllowed" clickable v-close-popup @click="adminOpen = true"
                  ><q-item-section>内容管理</q-item-section></q-item
                >
                <q-item clickable v-close-popup @click="onLogout"
                  ><q-item-section>退出登录</q-item-section></q-item
                >
              </q-list>
            </q-menu>
          </q-btn>
        </div>
      </q-toolbar>
    </q-header>
    <q-page-container>
      <q-page>
        <q-tab-panels v-model="tab" keep-alive class="bg-transparent">
          <q-tab-panel name="All" class="q-pa-none">
            <ItemFeed03
              ref="allFeed"
              :mine="false"
              :revision="listRevision"
              @changed="refreshProfile"
              @detail-closed="detailClosed"
            />
          </q-tab-panel>
          <q-tab-panel name="Mine" class="q-pa-none">
            <ItemFeed03
              ref="mineFeed"
              :mine="true"
              :revision="listRevision"
              @changed="refreshProfile"
            />
          </q-tab-panel>
          <q-tab-panel name="Info" class="q-pa-none">
            <div class="sg-page">
              <div class="row items-center q-gutter-sm q-mb-md">
                <h1 class="sg-title">个人中心</h1>
                <q-space />
                <q-select
                  v-model="themePreference"
                  :options="themeOptions"
                  label="显示主题"
                  outlined
                  emit-value
                  map-options
                  popup-content-class="sg-theme sg-menu"
                  style="min-width: 140px"
                />
              </div>
              <MyInfo03 :key="listRevision" @open-item="openItem" />
            </div>
          </q-tab-panel>
        </q-tab-panels>
      </q-page>
    </q-page-container>
    <q-footer class="sg-bottom">
      <q-tabs v-model="tab" align="justify" class="sg-nav">
        <q-tab
          v-for="entry in navigation"
          :key="entry.name"
          :name="entry.name"
          :icon="entry.icon"
          :label="entry.label"
        />
      </q-tabs>
    </q-footer>
    <Admin03 v-if="adminAllowed" v-model="adminOpen" />
    <q-dialog v-model="matchDialog" @show="focusMatchCandidate"
      ><q-card class="sg-theme sg-dialog"
        ><q-card-section><h2 class="sg-title">智能找物</h2></q-card-section
        ><q-card-section class="q-gutter-md"
          ><template v-if="matchForm"
            ><q-banner class="sg-note"
              >描述将用于寻找相反类型、未处理或处理中线索。点击匹配后，所选图片及必要描述可能发送给配置的
              AI 服务；不会发送账号信息。未配置 AI 或调用失败时使用规则匹配。</q-banner
            ><q-btn-toggle
              v-model="matchType"
              :options="[
                { label: '我丢失了物品', value: 0 },
                { label: '我捡到了物品', value: 1 },
              ]"
              toggle-color="primary"
            /><q-input
              v-model="matchDescription"
              type="textarea"
              outlined
              label="描述物品特征、时间和地点"
              maxlength="2000"
            /><label class="block"
              >查询图片（最多 3 张，每张 5 MB）<input
                type="file"
                multiple
                accept="image/jpeg,image/png,image/webp,image/gif"
                @change="chooseMatchImages"
            /></label>
            <div v-if="matchImages.length">已选择 {{ matchImages.length }} 张图片</div>
            <q-toggle v-model="matchLocation" label="按位置和半径匹配" /><template
              v-if="matchLocation"
              ><ItemMap03
                selectable
                :latitude="matchLatitude"
                :longitude="matchLongitude"
                @pick="pickMatchLocation" />
              <div class="row q-col-gutter-sm">
                <q-input
                  v-model.number="matchLatitude"
                  type="number"
                  label="纬度"
                  class="col-6"
                /><q-input
                  v-model.number="matchLongitude"
                  type="number"
                  label="经度"
                  class="col-6"
                /><q-input
                  v-model.number="matchRadius"
                  type="number"
                  label="半径（0.1–50 km）"
                  class="col-12"
                /></div></template
            ><q-btn
              color="primary"
              label="开始匹配"
              :loading="matching"
              :disable="!matchDescription.trim()"
              @click="runMatch"
            />
            <q-banner v-if="matchError" class="sg-error" role="alert">{{ matchError }}</q-banner>
          </template>
          <div v-if="matchResults" class="q-gutter-sm">
            <div class="row items-center justify-between">
              <span>{{ matchResults.candidates?.length || 0 }} 条候选线索</span>
              <q-btn flat label="修改查询" @click="matchForm = true" />
            </div>
            <q-banner class="sg-note"
              >匹配度用于候选排序。{{
                matchResults.engine === 'hybrid' ? 'AI 图文增强' : '基础规则匹配'
              }}
              · {{ matchResults.notice }}</q-banner
            ><q-banner v-if="!matchResults.candidates?.length" class="sg-note"
              >暂无候选线索，可补充描述后重试。</q-banner
            ><q-card
              v-for="candidate in matchResults.candidates"
              :key="candidate.candidate_id"
              :id="`sg-match-${candidate.candidate_id}`"
              tabindex="-1"
              flat
              bordered
              ><q-card-section
                ><div class="text-subtitle1">
                  {{ candidate.item.title }} · {{ candidate.score }} 分
                </div>
                <div>{{ candidate.reasons?.join('、') }}</div>
                <div class="text-caption">
                  分项贡献：<span v-for="(value, key) in candidate.components" :key="key"
                    >{{
                      {
                        text: '文本',
                        category: '类别',
                        image: '图像',
                        distance: '距离',
                        time: '时间',
                      }[key]
                    }}
                    {{ value }} 分 ·
                  </span>
                </div>
                <q-btn
                  flat
                  label="查看线索详情"
                  @click="openCandidate(candidate)" /></q-card-section
              ><q-card-actions
                ><q-btn
                  v-for="option in [
                    { value: 'same', label: '可能匹配' },
                    { value: 'not_same', label: '不匹配' },
                    { value: 'not_relevant', label: '不相关' },
                  ]"
                  :key="option.value"
                  flat
                  :label="option.label"
                  :aria-pressed="feedbackValues[candidate.candidate_id] === option.value"
                  :color="
                    feedbackValues[candidate.candidate_id] === option.value ? 'primary' : undefined
                  "
                  :disable="feedbackBusy.has(candidate.candidate_id)"
                  @click="feedback(candidate, option.value)" />
                <q-btn
                  v-if="feedbackValues[candidate.candidate_id]"
                  flat
                  label="撤回反馈"
                  :disable="feedbackBusy.has(candidate.candidate_id)"
                  @click="feedback(candidate, null)" /></q-card-actions
            ></q-card></div></q-card-section
        ><q-card-actions align="right"
          ><q-btn flat label="关闭" v-close-popup /></q-card-actions></q-card
    ></q-dialog>
  </q-layout>
</template>
