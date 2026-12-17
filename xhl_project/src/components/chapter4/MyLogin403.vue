<script setup lang="js">
import { reactive } from 'vue'
import { apiLoginAndGetMine, apiLogout } from '@/components/apis/webApi'
import { useAuthStore } from '@/stores/authStore'

const authStore = useAuthStore()
const loginData = reactive({
  username: authStore.loginName,
  password: authStore.password,
})

async function login() {
  try {
    await apiLoginAndGetMine(loginData)
  } catch {
    // The shared response interceptor reports request errors.
  }
}

async function logout() {
  try {
    await apiLogout()
  } catch {
    // Keep the current login state when the server rejects logout.
  }
}
</script>

<template>
  <q-form @submit.prevent="login">
    <q-input v-model="loginData.username" name="username" label="username" autocomplete="username" />
    <q-input
      v-model="loginData.password"
      name="password"
      label="password"
      type="password"
      autocomplete="current-password"
    />
    <div class="row q-gutter-sm q-pa-sm">
      <q-btn color="primary" flat dense type="submit">Login</q-btn>
      <q-btn :disable="!authStore.token" color="primary" flat dense @click="logout">
        Logout
      </q-btn>
    </div>
  </q-form>
</template>
