import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

/** 当前角色有权限进入的首页：管理员/教师进驾驶舱，学生进「我的学籍」 */
export function homePath(store) {
  if (store.has('dashboard:view')) return '/dashboard'
  if (store.has('student:self')) return '/mine'
  if (store.has('student:view')) return '/students'
  if (store.has('warning:view')) return '/warnings'
  return '/forbidden'
}

/**
 * 路由表 + 全局守卫。
 * meta.perm 为空表示无需权限；未登录一律跳登录页；
 * 已登录但缺少权限码时进入 403 提示页（后端 @PreAuthorize 仍会兜底）。
 */
const routes = [
  { path: '/login', name: 'login', component: () => import('../views/LoginView.vue'), meta: { layout: 'blank' } },
  {
    path: '/',
    component: () => import('../layouts/MainLayout.vue'),
    // 首页按角色决定：学生没有驾驶舱权限，直接进「我的学籍」
    redirect: () => homePath(useUserStore()),
    children: [
      { path: 'dashboard', name: 'dashboard', component: () => import('../views/DashboardView.vue'), meta: { title: '驾驶舱', sub: '学籍、成绩与毕业审核的总览视图', perm: 'dashboard:view' } },
      { path: 'students', name: 'students', component: () => import('../views/StudentsView.vue'), meta: { title: '学籍档案', sub: '按学号、班级、学籍状态检索，支持新增与编辑', perm: 'student:view' } },
      { path: 'changes', name: 'changes', component: () => import('../views/ChangesView.vue'), meta: { title: '异动审批', sub: '休学 / 复学 / 转专业 / 退学，走「提交—审核—归档」状态机', perm: 'change:view' } },
      { path: 'graduation', name: 'graduation', component: () => import('../views/GraduationView.vue'), meta: { title: '毕业审核', sub: '按培养方案批量预审，输出通过率与未通过原因', perm: 'graduation:audit' } },
      { path: 'warnings', name: 'warnings', component: () => import('../views/WarningsView.vue'), meta: { title: '学业预警', sub: '成绩预警与学分预警，可一键重新生成', perm: 'warning:view' } },
      { path: 'users', name: 'users', component: () => import('../views/UsersView.vue'), meta: { title: '用户管理', sub: '账号、角色、启停用与密码重置', perm: 'user:manage' } },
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

/** 本地缓存的用户信息是否可用（含权限码） */
function profileReady(user) {
  return Boolean(user && Array.isArray(user.permissions) && user.permissions.length > 0)
}

router.beforeEach(async (to) => {
  const store = useUserStore()
  if (to.name === 'login') {
    return true
  }
  if (!store.token) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  // 浏览器可能残留旧版本缓存的用户信息（没有权限码），
  // 这时先向 /auth/me 拉一次最新资料，再判断能不能进这一页，
  // 否则会被误判成「无权限」而被弹到 403。
  if (!profileReady(store.user)) {
    try {
      await store.fetchMe()
    } catch (e) {
      store.logout()
      return { name: 'login', query: { redirect: to.fullPath } }
    }
  }

  const perm = to.meta && to.meta.perm
  if (perm && !store.has(perm)) {
    // 学生直接访问驾驶舱时，回自己的首页而不是报无权限
    if (to.name === 'dashboard') {
      return { path: homePath(store) }
    }
    return { name: 'forbidden' }
  }
  return true
})

export default router
