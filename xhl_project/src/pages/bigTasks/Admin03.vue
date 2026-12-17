<script setup>
import { ref, watch } from 'vue'
import { apiGetData, apiPostData } from '@/components/apis/webApi'

defineOptions({ name: 'CommunityAdmin03' })

const open = defineModel({ type: Boolean, default: false })
const section = ref('open')
const rows = ref([])
const reports = ref([])
const action = ref(null)
const note = ref('')
const busy = ref(false)
const saving = ref(false)
const more = ref(false)
const error = ref('')
let version = 0

async function load(append = false) {
  const current = ++version
  busy.value = true
  error.value = ''
  try {
    if (section.value === 'evaluation') {
      const result = await apiGetData('/admin/matching/evaluation')
      if (current === version) reports.value = result.reports
    } else {
      const result = await apiGetData('/admin/reports/', {
        params: { status: section.value, skip: append ? rows.value.length : 0 },
      })
      if (current !== version) return
      rows.value = append ? [...rows.value, ...result.items] : result.items
      more.value = result.has_more
    }
  } catch (e) {
    if (current === version) error.value = e.message
  } finally {
    if (current === version) busy.value = false
  }
}

function choose(row, kind) {
  action.value = { row, kind }
  note.value = ''
  error.value = ''
}

async function resolve() {
  if (saving.value || !note.value.trim()) return
  saving.value = true
  error.value = ''
  const { row, kind } = action.value
  try {
    if (kind === 'restore' || kind === 'hide-again') {
      await apiPostData(`/admin/${row.target_type}s/${row.target_id}/visibility`, {
        hidden: kind === 'hide-again',
        reason: note.value.trim(),
      })
    } else {
      await apiPostData(`/admin/reports/${row.id}/resolve`, {
        action: kind,
        note: note.value.trim(),
      })
    }
    action.value = null
    await load()
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}

async function evaluate(mode) {
  if (saving.value) return
  saving.value = true
  error.value = ''
  try {
    await apiPostData('/admin/matching/evaluation/run', null, { params: { mode }, timeout: 300000 })
    await load()
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}

watch([open, section], ([visible]) => {
  action.value = null
  if (visible) {
    rows.value = []
    more.value = false
    load()
  } else version++
})

const reasons = {
  spam: '垃圾信息或广告',
  privacy: '泄露个人信息',
  abuse: '骚扰或不当内容',
  other: '其他',
}
const actions = {
  hide: '隐藏并结案',
  dismiss: '驳回',
  false_report: '标为误报',
  restore: '恢复内容',
  'hide-again': '隐藏内容',
}
const percent = (value) => `${(value * 100).toFixed(1)}%`
</script>

<template>
  <q-dialog v-model="open" :persistent="saving" :maximized="$q.screen.lt.sm">
    <q-card class="sg-theme sg-dialog sg-review">
      <q-card-section class="row items-center">
        <h2 class="sg-title">内容管理</h2>
        <q-space />
        <q-btn flat round icon="close" aria-label="关闭内容管理" :disable="saving" v-close-popup />
      </q-card-section>
      <q-tabs v-model="section" align="left" class="sg-nav">
        <q-tab name="open" label="待处理" :disable="saving" />
        <q-tab name="resolved" label="处理记录" :disable="saving" />
        <q-tab name="evaluation" label="匹配评测" :disable="saving" />
      </q-tabs>
      <q-separator />
      <q-card-section>
        <q-banner v-if="error" class="sg-error q-mb-md" role="alert">
          {{ error }}
          <template v-if="!action" #action
            ><q-btn flat label="重新加载" @click="load()"
          /></template>
        </q-banner>
        <p v-if="busy" role="status">正在加载…</p>
        <template v-if="section === 'evaluation'">
          <p>固定标注样例用于比较候选排序。样本量较小，结果仅反映这组样例。</p>
          <div class="row q-gutter-sm">
            <q-btn
              color="primary"
              label="运行规则评测"
              :disable="saving"
              @click="evaluate('rules')"
            />
            <q-btn outline label="运行图文评测" :disable="saving" @click="evaluate('hybrid')" />
          </div>
          <p v-if="saving" role="status">正在运行评测…</p>
          <p v-else-if="!busy && !reports.length">暂无评测记录</p>
          <article v-for="report in reports" :key="report.requested_mode" class="sg-row">
            <strong>{{ report.requested_mode === 'rules' ? '基础规则' : '图文增强请求' }}</strong>
            <div class="sg-meta">
              {{ report.dataset_version }} · {{ report.ranking_version }} ·
              {{ report.sample_count }} 个查询
            </div>
            <div>
              P@{{ report.k }} {{ percent(report.precision_at_k) }} · Recall@{{ report.k }}
              {{ percent(report.recall_at_k) }} · MRR {{ report.mrr.toFixed(3) }}
            </div>
            <div>
              中位耗时 {{ report.duration_ms.median }} ms · 规则
              {{ report.mode_distribution.rules || 0 }} 次 · 图文
              {{ report.mode_distribution.hybrid || 0 }} 次
            </div>
            <div v-if="report.requested_mode === 'hybrid'">
              降级比例 {{ percent(report.fallback_rate) }}
            </div>
          </article>
        </template>
        <template v-else>
          <p v-if="!busy && !error && !rows.length">
            暂无{{ section === 'open' ? '待处理举报' : '处理记录' }}
          </p>
          <article v-for="row in rows" :key="row.id" class="sg-row">
            <div class="sg-meta">
              举报 #{{ row.id }} · {{ row.target_type === 'item' ? '线索' : '留言' }} #{{
                row.target_id
              }}
              · {{ reasons[row.reason] }}
            </div>
            <strong>{{ row.target?.label || '关联内容已删除或无文字' }}</strong>
            <div v-if="row.description">{{ row.description }}</div>
            <div v-if="row.target?.hidden" class="sg-meta">内容已隐藏</div>
            <div v-if="row.resolution">{{ actions[row.resolution] }} · {{ row.note }}</div>
            <div class="row q-gutter-xs">
              <template v-if="section === 'open'">
                <q-btn
                  flat
                  color="negative"
                  label="隐藏并结案"
                  :disable="!row.target || saving"
                  @click="choose(row, 'hide')"
                />
                <q-btn flat label="驳回" :disable="saving" @click="choose(row, 'dismiss')" />
                <q-btn
                  flat
                  label="标为误报"
                  :disable="saving"
                  @click="choose(row, 'false_report')"
                />
              </template>
              <q-btn
                v-else-if="row.target?.hidden"
                flat
                label="恢复内容"
                :disable="saving"
                @click="choose(row, 'restore')"
              />
              <q-btn
                v-else-if="row.target"
                flat
                color="negative"
                label="隐藏内容"
                :disable="saving"
                @click="choose(row, 'hide-again')"
              />
            </div>
            <q-form v-if="action?.row.id === row.id" class="q-mt-sm" @submit.prevent="resolve">
              <q-input
                v-model="note"
                outlined
                type="textarea"
                :label="`${actions[action.kind]}的处理理由`"
                maxlength="1000"
              />
              <div class="row justify-end q-gutter-sm q-mt-sm">
                <q-btn autofocus flat label="取消" :disable="saving" @click="action = null" />
                <q-btn
                  color="primary"
                  type="submit"
                  :label="`确认${actions[action.kind]}`"
                  :disable="!note.trim()"
                  :loading="saving"
                />
              </div>
            </q-form>
          </article>
          <q-btn v-if="more" flat label="加载更多" :loading="busy" @click="load(true)" />
        </template>
      </q-card-section>
    </q-card>
  </q-dialog>
</template>
