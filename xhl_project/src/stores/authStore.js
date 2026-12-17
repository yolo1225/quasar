import { defineStore } from 'pinia'
import dayjs from 'dayjs'

export const baseUrl = import.meta.env.VITE_BASE_URL ?? 'http://localhost:8000'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    loginName: '',
    password: '',
    isLogin: false,
    token: '',
    name: '',
    email: '',
    uuid: '',
    avatar: '',
    item_count: 0,
    comment_count: 0,
    baseUrl,
  }),
  getters: {
    getAvatarFullPath: (state) => (url) =>
      /^(https?:|data:|blob:)/i.test(url || '') ? url : state.baseUrl + (url || ''),
    isAuthor: (state) => (uuid) => uuid === state.uuid,
    getFullUrlPath: (state) => (url) =>
      /^(https?:|data:|blob:)/i.test(url || '') ? url : state.baseUrl + (url || ''),
    getTimeStamp: () => (value) => dayjs(value).format('YYYY-MM-DD HH:mm:ss'),
    getDate: () => (value) => dayjs(value).format('YYYY-MM-DD'),
    getTime: () => (value) => dayjs(value).format('HH:mm:ss'),
  },
  actions: {
    setToken(token) {
      this.token = token
    },
    setBaseUrl(url) {
      this.baseUrl = url
    },
    setLoginData(loginData) {
      this.loginName = loginData.username
      this.password = ''
    },
    setLogout() {
      this.token = ''
      this.isLogin = false
      this.clearUser()
    },
    setLogin(value = true) {
      this.isLogin = value
    },
    updateUser(user) {
      this.name = user.name ?? this.name
      this.email = user.email ?? this.email
      this.uuid = user.uuid ?? this.uuid
      this.avatar = user.avatar
      this.item_count = user.item_count ?? this.item_count
      this.comment_count = user.comment_count ?? this.comment_count
    },
    clearUser() {
      this.name = ''
      this.email = ''
      this.uuid = ''
      this.avatar = ''
      this.item_count = 0
      this.comment_count = 0
    },
  },
  persist: {
    pick: [
      'loginName',
      'isLogin',
      'token',
      'name',
      'email',
      'uuid',
      'avatar',
      'item_count',
      'comment_count',
    ],
    afterHydrate: ({ store }) => {
      store.setBaseUrl(baseUrl)
      store.password = ''
    },
  },
})
