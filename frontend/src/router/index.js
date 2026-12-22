import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

/** 当前角色有权限进入的首页 */
export function homePath(store) {
  if (store.has('dashboard:view')) return '/dashboard'
  if (store.has('score:entry')) return '/scores'
  if (store.has('student:self')) return '/mine'
  if (store.has('student:view')) return '/students'
  if (store.has('notice:view')) return '/notices'
  return '/forbidden'
}

/**
 * 路由表 + 全局守卫。
 * meta.perm 为空表示无需权限；未登录一律跳登录页；
 * 学生 / 教师首次登录（mustChangePassword）强制先去改密页，改完才能进系统。
 */
const routes = [
  { path: '/login', name: 'login', component: () => import('../views/LoginView.vue'), meta: { layout: 'blank' } },
  { path: '/change-password', name: 'change-password', component: () => import('../views/ChangePasswordView.vue'), meta: { layout: 'blank' } },
  { path: '/forgot-password', name: 'forgot-password', component: () => import('../views/ForgotPasswordView.vue'), meta: { layout: 'blank' } },
  {
    path: '/',
    component: () => import('../layouts/MainLayout.vue'),
    redirect: () => homePath(useUserStore()),
    children: [
      { path: 'dashboard', name: 'dashboard', component: () => import('../views/DashboardView.vue'), meta: { title: '驾驶舱', sub: '学籍、成绩与毕业审核的总览视图', perm: 'dashboard:view' } },
      { path: 'students', name: 'students', component: () => import('../views/StudentsView.vue'), meta: { title: '学籍档案', sub: '辅导员只看本班；院系教务只看本院；管理员可查看全部', perm: 'student:view' } },
      { path: 'changes', name: 'changes', component: () => import('../views/ChangesView.vue'), meta: { title: '异动审批', sub: '学生申请 → 辅导员审核 → 院系教务终审 → 归档', perm: 'change:view' } },
      { path: 'mine-changes', name: 'mine-changes', component: () => import('../views/MyChangesView.vue'), meta: { title: '我的异动申请', sub: '提交休学 / 复学 / 转专业 / 退学申请并跟踪进度', perm: 'change:apply' } },
      { path: 'graduation', name: 'graduation', component: () => import('../views/GraduationView.vue'), meta: { title: '毕业审核', sub: '按培养方案批量预审，输出通过率与未通过原因', perm: 'graduation:audit' } },
      { path: 'warnings', name: 'warnings', component: () => import('../views/WarningsView.vue'), meta: { title: '学业预警', sub: '成绩预警与学分预警，可一键重新生成', perm: 'warning:view' } },
      { path: 'scores', name: 'scores', component: () => import('../views/ScoreEntryView.vue'), meta: { title: '成绩录入', sub: '只列出自己所教课程的学生学号与分数', perm: 'score:entry' } },
      { path: 'score-board', name: 'score-board', component: () => import('../views/ScoreBoardView.vue'), meta: { title: '成绩查询', sub: '辅导员只看本班；院系教务只看本院；管理员可查看全部', perm: 'score:view' } },
      { path: 'my-graduation', name: 'my-graduation', component: () => import('../views/MyGraduationView.vue'), meta: { title: '我的毕业预审', sub: '查看毕业预审结果并提交申诉', perm: 'student:self' } },
      { path: 'roles', name: 'roles', component: () => import('../views/RolesView.vue'), meta: { title: '角色权限', sub: '角色-权限配置（RBAC 三表）', perm: 'role:manage' } },
      { path: 'settings', name: 'settings', component: () => import('../views/SettingsView.vue'), meta: { title: '系统设置', sub: '预警规则阈值', perm: 'setting:manage' } },
      { path: 'logs', name: 'logs', component: () => import('../views/LogsView.vue'), meta: { title: '操作日志', sub: '登录与业务操作留痕', perm: 'log:view' } },
      { path: 'teachers', name: 'teachers', component: () => import('../views/TeachersView.vue'), meta: { title: '教师管理', sub: '任课老师与辅导员账号，工号自动顺延', perm: 'teacher:manage' } },
      { path: 'users', name: 'users', component: () => import('../views/UsersView.vue'), meta: { title: '用户管理', sub: '账号、角色、启停用与密码重置', perm: 'user:manage' } },
      { path: 'notices', name: 'notices', component: () => import('../views/NoticesView.vue'), meta: { title: '通知中心', sub: '申请进度、学业预警与系统消息', perm: 'notice:view' } },
      { path: 'profile', name: 'profile', component: () => import('../views/ProfileView.vue'), meta: { title: '我的信息', sub: '个人身份与所管理的班级', perm: 'profile:view' } },
      { path: 'mine', name: 'mine', component: () => import('../views/MineView.vue'), meta: { title: '我的学籍', sub: '只能看到自己的档案（数据级权限）', perm: 'student:self' } },
      { path: 'forbidden', name: 'forbidden', component: () => import('../views/ForbiddenView.vue'), meta: { title: '无权限', sub: '', perm: null } }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

function profileReady(user) {
  return Boolean(user && Array.isArray(user.permissions) && user.permissions.length > 0)
}

router.beforeEach(async (to) => {
  const store = useUserStore()
  if (to.name === 'login' || to.name === 'forgot-password') {
    return true
  }
  if (!store.token) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  // 本地缓存可能没有权限码（旧版本残留），先补一次用户资料
  if (!profileReady(store.user) || store.mustChangePassword === undefined) {
    try {
      await store.fetchMe()
    } catch (e) {
      store.logout()
      return { name: 'login', query: { redirect: to.fullPath } }
    }
  }

  // 首次登录（学生 / 教师）必须先改密码，完成“注册”
  if (store.mustChangePassword && to.name !== 'change-password') {
    return { name: 'change-password' }
  }

  const perm = to.meta && to.meta.perm
  if (perm && !store.has(perm)) {
    if (to.name === 'dashboard') {
      return { path: homePath(store) }
    }
    return { name: 'forbidden' }
  }
  return true
})

export default router
