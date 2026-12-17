<script setup lang="js">
import { reactive, ref } from 'vue'
import { useAuthStore } from '@/stores/authStore'

const authStore = useAuthStore()
const state = authStore.$state
const userInfo = reactive({
  name: authStore.name,
  email: authStore.email,
  uuid: authStore.uuid,
  isLogin: authStore.isLogin,
})
const dateRef = ref('')

function updateDate() {
  dateRef.value = new Date().toISOString()
}

function generateUser() {
  const num = Date.now()
  Object.assign(userInfo, {
    name: `${num % 10}Tom`,
    isLogin: num % 2 === 0,
    email: `${num % 10}@test.com`,
    uuid: String(num),
    avatar: '',
    item_count: num % 100,
    comment_count: num % 50,
  })
}

updateDate()
</script>

<template>
  <div class="q-pa q-gutter-sm">
    <q-banner class="bg-primary text-white">徐何乐 24211860112</q-banner>

    <div class="column items-start q-gutter-sm q-pa-sm" style="max-width: 400px">
      <q-btn @click="updateDate">UpdateDate: {{ dateRef }}</q-btn>
      <p>authStore.getTime(): {{ authStore.getTime(dateRef) }}</p>
      <p>authStore.getDate(): {{ authStore.getDate(dateRef) }}</p>
      <p>authStore.getTimeStamp(): {{ authStore.getTimeStamp(dateRef) }}</p>
      <q-btn @click="generateUser">generateUser()</q-btn>
      <q-btn @click="authStore.updateUser(userInfo)">Save data to Pinia</q-btn>
      <q-btn @click="authStore.$reset()">Reset Pinia data</q-btn>

      <p class="preserve-format">userInfo: {{ JSON.stringify(userInfo, null, 2) }}</p>
      <p class="preserve-format">authStore.$state: {{ JSON.stringify(state, null, 2) }}</p>

      <q-item clickable>
        <q-item-section avatar>
          <q-avatar v-if="authStore.avatar">
            <q-img :src="authStore.getAvatarFullPath(authStore.avatar)" />
          </q-avatar>
          <q-avatar v-else color="primary" text-color="white">
            {{ authStore.name?.at(0)?.toUpperCase() }}
          </q-avatar>
        </q-item-section>
        <q-item-section>
          <q-item-label>{{ authStore.loginName }}</q-item-label>
          <q-item-label caption>{{ authStore.name }}</q-item-label>
        </q-item-section>
      </q-item>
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
