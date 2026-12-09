import http from './http'

/** 认证 */
export const authApi = {
  me: () => http.get('/auth/me')
}

/** 基础数据（院系/专业/班级/学期/异动类型） */
export const metaApi = {
  load: () => http.get('/meta')
}

/** 学籍 */
export const studentApi = {
  page: (params) => http.get('/students/page', { params }),
  detail: (id) => http.get(`/students/${id}`),
  mine: () => http.get('/students/me'),
  create: (body) => http.post('/students', body),
  update: (id, body) => http.put(`/students/${id}`, body),
  remove: (id) => http.delete(`/students/${id}`)
}

/** 学籍异动 */
export const changeApi = {
  page: (params) => http.get('/status-changes/page', { params }),
  detail: (id) => http.get(`/status-changes/${id}`),
  apply: (body) => http.post('/status-changes', body),
  submit: (id) => http.post(`/status-changes/${id}/submit`),
  audit: (id, body) => http.post(`/status-changes/${id}/audit`, body),
  archive: (id) => http.post(`/status-changes/${id}/archive`)
}

/** 学分 */
export const creditApi = {
  summary: (studentId) => http.get(`/credits/${studentId}`)
}

/** 毕业审核 */
export const graduationApi = {
  batch: (majorId, grade) => http.post(`/graduation/audit/batch?majorId=${majorId}&grade=${grade}`),
  page: (params) => http.get('/graduation/page', { params })
}

/** 学业预警 */
export const warningApi = {
  page: (params) => http.get('/warnings/page', { params }),
  generate: (semester) => http.post(`/warnings/generate?semester=${encodeURIComponent(semester)}`),
  handle: (id) => http.post(`/warnings/${id}/handle`)
}

/** 驾驶舱 */
export const dashboardApi = {
  summary: () => http.get('/dashboard/summary')
}

/** 报表导出（返回 blob 响应，由调用方触发下载） */
export const exportApi = {
  students: (params) => http.get('/export/students', { params, responseType: 'blob' }),
  graduation: (params) => http.get('/export/graduation', { params, responseType: 'blob' })
}

/** 用户管理（仅管理员） */
export const userApi = {
  page: (params) => http.get('/users/page', { params }),
  update: (id, body) => http.put(`/users/${id}`, body),
  resetPassword: (id) => http.post(`/users/${id}/reset-password`),
  unlock: (id) => http.post(`/users/${id}/unlock`)
}
