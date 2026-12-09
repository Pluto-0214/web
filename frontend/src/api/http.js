import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'
import { useUserStore } from '../stores/user'

/**
 * Axios 实例：统一带令牌、统一解析 {code, message, data}、统一处理 401/403。
 * 对应需求说明书第 5 节的「统一响应体 + Bearer 鉴权」。
 */
const http = axios.create({
  baseURL: '/api',
  timeout: 15000
})

http.interceptors.request.use((config) => {
  const store = useUserStore()
  if (store.token) {
    config.headers.Authorization = `Bearer ${store.token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => {
    // 文件下载（responseType: 'blob'）不走 JSON 解析，直接把原始响应交给调用方
    if (response.config && response.config.responseType === 'blob') {
      return response
    }
    const payload = response.data
    if (payload && payload.code === 200) {
      return payload.data
    }
    const message = (payload && payload.message) || '请求失败'
    ElMessage.error(message)
    return Promise.reject(new Error(message))
  },
  (error) => {
    const status = error.response && error.response.status
    const message =
      (error.response && error.response.data && error.response.data.message) ||
      (status === 401 ? '登录状态已失效，请重新登录' : '网络异常，请稍后重试')

    if (status === 401) {
      const store = useUserStore()
      store.logout()
      if (router.currentRoute.value.name !== 'login') {
        router.replace({ name: 'login' })
      }
    }
    ElMessage.error(message)
    return Promise.reject(new Error(message))
  }
)

export default http
