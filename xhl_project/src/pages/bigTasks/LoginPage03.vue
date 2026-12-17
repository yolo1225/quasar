<script setup>
import { reactive, ref } from 'vue'
import { useQuasar } from 'quasar'
import { useRoute, useRouter } from 'vue-router'
import './theme'
import { apiLoginAndGetMine, apiRegister } from '@/components/apis/webApi'

const $q = useQuasar()
const router = useRouter()
const route = useRoute()
const errorMessage = ref('')
const registerMode = ref(false)
const busy = ref(false)
const form = reactive({ username: '', password: '', confirmPassword: '', name: '' })
const emailRule = [(v) => /.+@.+\..+/.test(v) || '请输入有效邮箱']
const passwordRule = [(v) => String(v).length >= 6 || '密码至少 6 位']
async function submit() {
  if (busy.value) return
  errorMessage.value = ''
  if (registerMode.value && form.password !== form.confirmPassword) {
    errorMessage.value = '两次密码不一致'
    return
  }
  busy.value = true
  try {
    if (registerMode.value) {
      await apiRegister({ email: form.username, password: form.password, name: form.name.trim() })
      $q.notify({ type: 'positive', message: '注册成功，请登录' })
      registerMode.value = false
    } else {
      await apiLoginAndGetMine({ username: form.username, password: form.password })
      router.replace({ path: '/big-task03', query: route.query })
    }
  } catch (error) {
    errorMessage.value = error.message || '操作失败'
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <q-layout view="hHh lpR fFf" class="sg-theme sg-layout">
    <q-header class="sg-top">
      <q-toolbar class="sg-toolbar">
        <q-btn flat round icon="arrow_back" aria-label="返回拾光" replace to="/big-task03" />
        <span class="sg-brand">拾光</span>
      </q-toolbar>
    </q-header>
    <q-page-container>
      <q-page class="sg-page">
        <div class="sg-auth">
          <h1 class="sg-title">{{ registerMode ? '注册账号' : '登录拾光' }}</h1>
          <q-form class="q-gutter-md" @submit.prevent="submit">
            <q-banner v-if="errorMessage" class="sg-error" role="alert">{{
              errorMessage
            }}</q-banner>
            <q-input
              v-model="form.username"
              outlined
              label="邮箱"
              autocomplete="username"
              :rules="emailRule"
              lazy-rules
            />
            <q-input
              v-model="form.password"
              outlined
              label="密码"
              type="password"
              :autocomplete="registerMode ? 'new-password' : 'current-password'"
              :rules="passwordRule"
              lazy-rules
            />
            <q-input
              v-if="registerMode"
              v-model="form.confirmPassword"
              outlined
              label="确认密码"
              type="password"
              :rules="passwordRule"
              lazy-rules
            />
            <q-input
              v-if="registerMode"
              v-model="form.name"
              outlined
              label="昵称（2–30 个字符）"
              :rules="[
                (v) => (v.trim().length >= 2 && v.trim().length <= 30) || '昵称至少 2 个字符',
              ]"
            />
            <q-btn color="primary" class="full-width" type="submit" :loading="busy">{{
              registerMode ? '注册' : '登录'
            }}</q-btn>
            <q-btn flat class="full-width" type="button" @click="registerMode = !registerMode">{{
              registerMode ? '已有账号，去登录' : '注册新账号'
            }}</q-btn>
          </q-form>
        </div></q-page
      ></q-page-container
    >
  </q-layout>
</template>
