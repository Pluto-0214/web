import { defineStore } from 'pinia'
import http from '../api/http'

const TOKEN_KEY = 'co_token'
const USER_KEY = 'co_user'

/**
 * 用户状态（Pinia）。
 * 负责：登录、登出、刷新后恢复身份、权限码判断。
 */
export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: JSON.parse(localStorage.getItem(USER_KEY) || 'null'),
    /** 学生 / 教师首次登录必须先改密码再进系统 */
    mustChangePassword: false
  }),
  getters: {
    roleCode: (s) => (s.user ? s.user.roleCode : ''),
    permissions: (s) => (s.user && s.user.permissions) || []
  },
  actions: {
    async login(username, password) {
      const data = await http.post('/auth/login', { username, password })
      this.applyLogin(data)
      return data.user
    },
    /** 写入登录态（登录、改密后换新令牌都用它） */
    applyLogin(data) {
      this.token = data.token
      this.user = data.user
      this.mustChangePassword = !!data.user.mustChangePassword
      localStorage.setItem(TOKEN_KEY, data.token)
      localStorage.setItem(USER_KEY, JSON.stringify(data.user))
    },
    async fetchMe() {
      const user = await http.get('/auth/me')
      this.user = user
      this.mustChangePassword = !!user.mustChangePassword
      localStorage.setItem(USER_KEY, JSON.stringify(user))
      return user
    },
    has(permission) {
      return this.permissions.includes(permission)
    },
    isAffairs() {
      return this.roleCode === 'ADMIN' || this.roleCode === 'AFFAIRS'
    },
    markPasswordChanged() {
      this.mustChangePassword = false
      if (this.user) {
        this.user.mustChangePassword = false
        localStorage.setItem(USER_KEY, JSON.stringify(this.user))
      }
    },
    logout() {
      this.token = ''
      this.mustChangePassword = false
      this.user = null
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
    }
  }
})
