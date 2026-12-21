import http from './http'

/** 认证 */
export const authApi = {
  me: () => http.get('/auth/me'),
  changePassword: (body) => http.post('/auth/change-password', body),
  forgotCode: (username) => http.post('/auth/forgot-password/code', { username }),
  forgotReset: (body) => http.post('/auth/forgot-password/reset', body)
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
  remove: (id) => http.delete(`/students/${id}`),
  uploadPhoto: (id, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return http.post(`/students/${id}/photo`, fd)
  },
  archive: (id, body) => http.post(`/students/${id}/archive`, body),
  archives: (id) => http.get(`/students/${id}/archives`)
}

/** 学籍异动 */
export const changeApi = {
  page: (params) => http.get('/status-changes/page', { params }),
  detail: (id) => http.get(`/status-changes/${id}`),
  apply: (body) => http.post('/status-changes', body),
  update: (id, body) => http.put(`/status-changes/${id}`, body),
  submit: (id) => http.post(`/status-changes/${id}/submit`),
  withdraw: (id) => http.post(`/status-changes/${id}/withdraw`),
  remove: (id) => http.delete(`/status-changes/${id}`),
  teacherAudit: (id, body) => http.post(`/status-changes/${id}/teacher-audit`, body),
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
  preview: (studentNo) => http.get(`/graduation/preview/${encodeURIComponent(studentNo)}`),
  manualAudit: (body) => http.post('/graduation/manual-audit', body),
  page: (params) => http.get('/graduation/page', { params }),
  my: () => http.get('/graduation/my'),
  submitAppeal: (body) => http.post('/graduation/appeals', body),
  myAppeals: () => http.get('/graduation/appeals/my'),
  appealPage: (params) => http.get('/graduation/appeals/page', { params }),
  handleAppeal: (id, body) => http.post(`/graduation/appeals/${id}/handle`, body)
}

/** 学业预警 */
export const warningApi = {
  page: (params) => http.get('/warnings/page', { params }),
  generate: (semester) => http.post(`/warnings/generate?semester=${encodeURIComponent(semester)}`),
  handle: (id, note) => http.post(`/warnings/${id}/handle`, null, { params: { note } })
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
  create: (body) => http.post('/users', body),
  remove: (id) => http.delete(`/users/${id}`),
  classes: (id) => http.get(`/users/${id}/counselor-classes`),
  saveClasses: (id, classIds) => http.put(`/users/${id}/counselor-classes`, { classIds }),
  update: (id, body) => http.put(`/users/${id}`, body),
  resetPassword: (id) => http.post(`/users/${id}/reset-password`),
  unlock: (id) => http.post(`/users/${id}/unlock`)
}

/** 教师管理（教务 / 管理员） */
export const teacherApi = {
  page: (params) => http.get('/teachers/page', { params }),
  create: (body) => http.post('/teachers', body),
  toggle: (id) => http.put(`/teachers/${id}/status`),
  remove: (id) => http.delete(`/teachers/${id}`),
  resetPassword: (id) => http.post(`/teachers/${id}/reset-password`),
  classes: (id) => http.get(`/teachers/${id}/classes`),
  saveClasses: (id, classIds) => http.put(`/teachers/${id}/classes`, { classIds })
}

/** 成绩 */
export const scoreApi = {
  courses: () => http.get('/scores/courses'),
  entry: (courseId) => http.get('/scores/entry', { params: { courseId } }),
  students: (courseId) => http.get('/scores/students', { params: { courseId } }),
  save: (scoreId, totalScore) => http.post(`/scores/${scoreId}`, { scoreId, totalScore }),
  publish: (body) => http.post('/scores/publish', body),
  publishOne: (scoreId) => http.post(`/scores/${scoreId}/publish`),
  create: (body) => http.post('/scores', body),
  remove: (scoreId) => http.delete(`/scores/${scoreId}`),
  logs: (scoreId) => http.get(`/scores/${scoreId}/logs`),
  page: (params) => http.get('/scores/page', { params })
}

/** 通知中心 */
export const noticeApi = {
  my: (params) => http.get('/notifications/my', { params }),
  read: (id) => http.post(`/notifications/${id}/read`),
  readAll: () => http.post('/notifications/read-all')
}

/** 操作日志（管理员/教务） */
export const logApi = {
  page: (params) => http.get('/logs/page', { params })
}

/** 批量导入（Excel） */
const upload = (url, file) => {
  const fd = new FormData()
  fd.append('file', file)
  return http.post(url, fd)
}

export const importApi = {
  students: (file) => upload('/import/students', file),
  teachers: (file) => upload('/import/teachers', file),
  scores: (file) => upload('/import/scores', file),
  users: (file) => upload('/import/users', file),
  template: (type) => http.get(`/import/template/${type}`, { responseType: 'blob' })
}

/** 系统设置（预警阈值） */
export const settingApi = {
  all: () => http.get('/settings'),
  update: (values) => http.put('/settings', values)
}

/** 角色与权限（RBAC 三表） */
export const roleApi = {
  roles: () => http.get('/roles'),
  permissions: () => http.get('/roles/permissions'),
  save: (roleCode, codes) => http.put(`/roles/${roleCode}/permissions`, { codes })
}

/** 审批流配置 */
export const approvalApi = {
  stages: () => http.get('/approval/stages'),
  save: (rows) => http.put('/approval/stages', rows)
}

/** 异动附件 */
export const attachmentApi = {
  list: (changeId) => http.get(`/attachments/${changeId}`),
  upload: (changeId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return http.post(`/attachments/${changeId}`, fd)
  },
  remove: (id) => http.delete(`/attachments/${id}`),
  download: (id) => http.get(`/attachments/download/${id}`, { responseType: 'blob' })
}

/** 我的信息 */
export const profileApi = {
  me: () => http.get('/profile/me')
}
