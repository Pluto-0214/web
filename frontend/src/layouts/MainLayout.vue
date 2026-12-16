<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="side-brand">
        <div class="brand-mark">橙</div>
        <div>
          <strong>云橙教务</strong>
          <span>CLOUDORANGE</span>
        </div>
      </div>

      <nav class="nav">
        <router-link
          v-for="item in navItems"
          :key="item.name"
          :to="{ name: item.name }"
          class="nav-item"
          :class="{ active: route.name === item.name }"
        >
          <span>{{ item.meta.title }}</span>
          <el-badge v-if="item.name === 'notices' && notice.unread" :value="notice.unread" class="nav-badge" />
        </router-link>
      </nav>

      <div class="side-foot">
        <div class="who">
          <div class="avatar">{{ (store.user?.realName || '?').slice(0, 1) }}</div>
          <div class="meta">
            <strong>{{ store.user?.realName }}</strong>
            <span>{{ store.user?.roleName }}</span>
          </div>
          <el-button link size="small" style="margin-left: auto" @click="onLogout">退出</el-button>
        </div>
      </div>
    </aside>

    <div class="main">
      <div class="topbar">
        <div>
          <h1>{{ route.meta.title }}</h1>
          <div class="sub">{{ route.meta.sub }}</div>
        </div>
        <div class="topbar-right">
          <el-tag class="tag-blue" effect="plain" round>{{ todayText() }}</el-tag>
          <el-tag type="warning" effect="plain" round>{{ store.user?.roleName }}</el-tag>
        </div>
      </div>

      <div v-if="notice.unread > 0" class="unread-hint" @click="router.push({ name: 'notices' })">
        你有 {{ notice.unread }} 条新通知，点击查看
      </div>

      <router-view v-slot="{ Component }">
        <component :is="Component" />
      </router-view>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import { useNoticeStore } from '../stores/notice'
import { todayText } from '../utils/format'
import { ElMessageBox, ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const store = useUserStore()
const notice = useNoticeStore()

// 从扁平化路由表里挑出「有标题的页面」，再按角色权限过滤、按固定顺序排列
const NAV_ORDER = ['dashboard', 'students', 'changes', 'mine-changes', 'graduation', 'warnings',
  'scores', 'score-board', 'teachers', 'users', 'logs', 'roles', 'settings', 'notices', 'my-graduation', 'mine', 'profile']
const navItems = computed(() =>
  router
    .getRoutes()
    .filter((r) => r.meta && r.meta.title && r.name !== 'forbidden')
    .filter((r) => !r.meta.perm || store.has(r.meta.perm))
    .sort((a, b) => NAV_ORDER.indexOf(a.name) - NAV_ORDER.indexOf(b.name))
)

onMounted(() => {
  if (store.has('notice:view')) notice.refresh()
})

// 切换页面时也刷新一次未读数（例如审批、异动、预警产生的新通知）
watch(
  () => route.name,
  () => {
    if (store.has('notice:view')) notice.refresh()
  }
)

async function onLogout() {
  await ElMessageBox.confirm('确定要退出登录吗？', '提示', { type: 'warning' })
  store.logout()
  notice.setUnread(0)
  ElMessage.success('已退出登录')
  router.replace({ name: 'login' })
}
</script>

<style scoped>
.nav-badge { margin-left: 6px; }
.unread-hint {
  margin: 0 0 12px;
  padding: 8px 14px;
  border-radius: 10px;
  background: #fff4e8;
  color: #b45309;
  font-size: 13px;
  cursor: pointer;
}
</style>
