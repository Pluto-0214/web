/** 学籍状态 → 颜色类 */
export const STUDENT_STATUS_CLASS = {
  在读: 'st-read',
  休学: 'st-leave',
  转专业: 'st-transfer',
  退学: 'st-quit',
  毕业: 'st-grad'
}

/** 异动状态 → [中文, 标签 class] */
export const CHANGE_STATUS = {
  DRAFT: ['草稿', 'tag-gray'],
  PENDING_TEACHER: ['待辅导员审核', 'tag-orange'],
  PENDING_AFFAIRS: ['待院系教务终审', 'tag-orange'],
  APPROVED: ['已通过', 'tag-mint'],
  REJECTED: ['已驳回', 'tag-pink'],
  ARCHIVED: ['已归档', 'tag-blue']
}

export function changeStatusText(status) {
  return (CHANGE_STATUS[status] || [status])[0]
}

export function changeStatusClass(status) {
  return (CHANGE_STATUS[status] || ['', 'tag-gray'])[1]
}

/** 一句问候语 */
export function greeting() {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 11) return '早上好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
}

/** 今天：2026-12-02 星期三 */
export function todayText() {
  const d = new Date()
  const week = ['日', '一', '二', '三', '四', '五', '六'][d.getDay()]
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${m}-${day} 星期${week}`
}

/** 空值显示为 — */
export function dash(v) {
  return v === null || v === undefined || v === '' ? '—' : v
}
