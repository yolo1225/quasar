import axios from 'axios'
import qs from 'qs'
import { ref } from 'vue'
import { useAuthStore } from '@/stores/authStore'

export const isLoadingRef = ref(false)
export const errorRef = ref(null)

let activeRequests = 0
let authStore = null

function updateLoadingState(change) {
  activeRequests = Math.max(0, activeRequests + change)
  isLoadingRef.value = activeRequests > 0
}

const client = axios.create({ timeout: 8000 })

client.interceptors.request.use(
  (config) => {
    authStore = useAuthStore()
    config.baseURL = authStore.baseUrl
    config.headers ??= {}
    if (authStore.token && !config.skipAuth) {
      config.headers.Authorization = authStore.token
    }
    delete config.skipAuth
    updateLoadingState(1)
    return config
  },
  (error) => Promise.reject(error),
)

client.interceptors.response.use(
  (response) => {
    updateLoadingState(-1)
    errorRef.value = null
    return response?.data
  },
  (error) => {
    updateLoadingState(-1)
    const status = error.response?.status
    const responseBody = error.response?.data
    const messages = {
      400: '用户名或密码错误',
      401: '用户未授权，请先登录',
      403: '登录成功，但当前账号无权访问该资源',
      404: '请求的路由或文件不存在',
      422: '请求数据字段不匹配',
    }
    if (status === 401 && error.config?.headers?.Authorization) useAuthStore().setLogout()
    errorRef.value = {
      status,
      message:
        responseBody?.detail ??
        responseBody?.message ??
        (typeof responseBody === 'string' ? responseBody : null) ??
        messages[status] ??
        error.message,
      data: responseBody,
      url: error.config?.url,
      hasAuthorization: Boolean(error.config?.headers?.Authorization),
    }
    const codes = {
      LOGIN_BAD_CREDENTIALS: '邮箱或密码错误',
      REGISTER_USER_ALREADY_EXISTS: '该邮箱已注册',
      REGISTER_INVALID_PASSWORD: '密码至少 6 位',
    }
    const detail = responseBody?.detail
    error.message =
      typeof detail === 'string'
        ? codes[detail] || detail
        : detail?.reason || messages[status] || '无法连接服务器，请检查网络或后端服务'
    errorRef.value.message = error.message
    return Promise.reject(error)
  },
)

export function apiGetData(url, config) {
  return client.get(url, config)
}

export function apiPostData(url, data, config) {
  return client.post(url, data, config)
}

export function apiDeleteData(url, config) {
  return client.delete(url, config)
}

export async function apiLogin(loginData) {
  authStore = useAuthStore()
  const data = await apiPostData('/auth/jwt/login', qs.stringify(loginData), {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    skipAuth: true,
  })
  const accessToken = data?.access_token ?? data?.data?.access_token
  if (!accessToken) {
    authStore.setLogout()
    errorRef.value = {
      status: 'login-response',
      message: '登录响应中没有 access_token，未发送个人信息请求',
      data,
    }
    throw new Error(errorRef.value.message)
  }

  authStore.setToken(`Bearer ${accessToken}`)
  authStore.setLoginData(loginData)
  authStore.setLogin(true)
  return data
}

export function apiRegister(data) {
  return apiPostData('/auth/register', data, { skipAuth: true })
}

export async function apiLogout() {
  const authStore = useAuthStore()
  const data = await apiPostData('/auth/jwt/logout', null)
  authStore.setLogout()
  return data
}

export async function apiGetMine() {
  authStore = useAuthStore()
  const data = await apiGetData('/users/brief-mine/')
  authStore.updateUser(data?.data ?? data)
  return data
}

export function apiUpdateMine(data) {
  return apiPostData('/users/rename/', data)
}

export async function apiLoginAndGetMine(loginData) {
  const loginResponse = await apiLogin(loginData)
  if (!authStore?.token) return loginResponse
  return apiGetMine()
}

export async function apiGetMyItems(type = 0, keyword = '', filters = {}) {
  const profile = await apiGetMine()
  const uuid = (profile?.data ?? profile)?.uuid
  if (!uuid) throw new Error('后端未返回用户 UUID，无法获取个人文章')
  return apiGetData(`/items/users/${encodeURIComponent(uuid)}`, {
    params: Object.fromEntries(
      Object.entries({ type, keyword, ...filters }).filter(
        ([, v]) => v !== null && v !== undefined && v !== '',
      ),
    ),
  })
}

export function apiGetAllItems(type = 0, keyword = '', filters = {}) {
  const params = Object.fromEntries(
    Object.entries({ type, keyword, ...filters }).filter(
      ([, value]) => value !== null && value !== undefined && value !== '',
    ),
  )
  return apiGetData('/items/', { params })
}

export function apiGetItemById(id) {
  return apiGetData(`/items/${id}`)
}

export function apiDeleteItem(id) {
  return apiDeleteData(`/deleteitem-byid/${id}`)
}

export function apiDeleteImage(url) {
  return apiDeleteData(url)
}

export function apiAddItemStar(id) {
  return apiPostData(`/items/put/addstar/${id}`, null)
}

export function apiPostItem(data) {
  const itemId = data?.id ?? 0
  const url = itemId > 0 ? `/items/put/${itemId}` : '/items/'
  const postData = {
    title: data?.title ?? '',
    description: data?.description ?? '',
    src: data?.src ?? '',
    price: data?.price ?? 0,
    vipPrice: data?.vipPrice ?? 0,
    content: data?.content ?? '',
    type: data?.type ?? 0,
    category: data?.category ?? 'other',
    location_text: data?.location_text ?? null,
    latitude: data?.latitude === '' ? null : (data?.latitude ?? null),
    longitude: data?.longitude === '' ? null : (data?.longitude ?? null),
  }
  return apiPostData(url, postData)
}

export async function apiUploadImage(file) {
  const formData = new FormData()
  formData.append('file', file)
  const data = await apiPostData('/uploadimage/', formData)
  return data?.src ?? data
}

export function apiGetComments(itemId, params = {}) {
  return apiGetData(`/comments/by-itemid/${itemId}`, { params })
}

export function apiPostComment(itemId, data) {
  return apiPostData(`/comments/${itemId}`, { content: data.content || '', order: 0, hint: '' })
}

export function apiDeleteComment(id) {
  return apiDeleteData(`/delete-comment/${id}`)
}

export function apiUpdateItemStatus(id, status) {
  return apiPostData(`/items/${id}/status`, { status })
}

export function apiMatchItems(data) {
  return apiPostData('/matches/', data, { timeout: 45000 })
}

export function apiMatchFeedback(sessionId, data) {
  return apiPostData(`/matches/${sessionId}/feedback`, data)
}

export function apiAddCommentImage(commentId, file) {
  const form = new FormData()
  form.append('file', file)
  return apiPostData(`/comments/${commentId}/images`, form)
}
