<script setup lang="js">
import { ref, watchEffect } from 'vue'
import axios from 'axios'
import qs from 'qs'
import { useAuthStore } from '@/stores/authStore'

const authStore = useAuthStore()
const baseUrl = authStore.baseUrl
const loginUrl = '/auth/jwt/login'
const logoutUrl = '/auth/jwt/logout'
const mineUrl = '/users/brief-mine/'
const client = axios.create({ baseURL: baseUrl, timeout: 8000 })
const ack = ref(null)

const auth_opt = {
  headers: {
    Authorization: authStore.token,
  },
}

watchEffect(() => {
  auth_opt.headers.Authorization = authStore.token
})

async function login() {
  try {
    const response = await client.post(
      loginUrl,
      qs.stringify({ username: authStore.loginName, password: authStore.password }),
    )
    const data = response.data?.data ?? response.data
    if (data?.access_token) {
      authStore.setLogin(true)
      authStore.setToken(`Bearer ${data.access_token}`)
    }
    ack.value = response.data
  } catch (error) {
    ack.value = error.response?.data ?? error.message
  }
}

async function logout() {
  try {
    ack.value = await client.post(logoutUrl, {}, auth_opt)
    authStore.setLogout()
  } catch (error) {
    ack.value = error.response?.data ?? error.message
  }
}

async function getMine() {
  try {
    const response = await client.get(mineUrl, auth_opt)
    const data = response.data?.data ?? response.data
    if (data) authStore.updateUser(data)
    ack.value = response.data
  } catch (error) {
    ack.value = error.response?.data ?? error.message
  }
}
</script>

<template>
  <div class="q-pa q-gutter-sm">
    <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>
    <div class="column q-pa-sm q-gutter-sm">
      <q-form class="column q-gutter-sm" @submit.prevent="login">
        <q-input v-model="authStore.loginName" name="username" label="username" />
        <q-input
          v-model="authStore.password"
          name="password"
          label="password"
          type="password"
        />
        <div class="row q-gutter-sm">
          <q-btn color="primary" flat dense type="submit">Login</q-btn>
          <q-btn color="primary" flat dense @click="logout">Logout</q-btn>
        </div>
      </q-form>
      <div class="row justify-start">
        <q-btn color="primary" flat dense @click.stop="getMine">getMine</q-btn>
      </div>
      <p class="preserve-format">authStore: {{ JSON.stringify(authStore.$state, null, 2) }}</p>
      <p class="preserve-format">ack: {{ JSON.stringify(ack, null, 2) }}</p>
    </div>
  </div>
</template>

<style scoped>
.preserve-format {
  white-space: pre-wrap;
  word-break: break-all;
  tab-size: 4;
  padding: 10px;
  border: 1px solid #eee;
}
</style>
