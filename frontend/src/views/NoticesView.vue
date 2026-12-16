<template>
  <div>
    <div class="card panel" style="display: flex; gap: 10px; align-items: center">
      <el-radio-group v-model="onlyUnread" @change="load">
        <el-radio-button :label="false">全部</el-radio-button>
        <el-radio-button :label="true">只看未读</el-radio-button>
      </el-radio-group>
      <el-tag type="danger" effect="light" round>未读 {{ unread }}</el-tag>
      <div style="flex: 1"></div>
      <el-button @click="readAll">全部标记已读</el-button>
    </div>

    <div class="card panel" style="margin-top: 14px" v-loading="loading">
      <el-empty v-if="!rows.length" description="暂无通知" />
      <div
        v-for="n in rows"
        :key="n.id"
        class="notice-item"
        :class="{ unread: n.isRead === 0 }"
        @click="openOne(n)"
      >
        <el-tag :type="typeTag(n.type)" effect="plain" round size="small">{{ typeText(n.type) }}</el-tag>
        <div class="notice-main">
          <div class="notice-title">{{ n.title }}</div>
          <div class="tiny">{{ n.content }}</div>
        </div>
        <div class="notice-side">
          <div class="tiny">{{ n.createdAt }}</div>
          <el-tag v-if="n.isRead === 0" type="danger" size="small" effect="light" round>未读</el-tag>
        </div>
      </div>

      <div style="display: flex; justify-content: flex-end; margin-top: 14px">
        <el-pagination
          v-model:current-page="page"
          :page-size="10"
          :total="total"
          layout="total, prev, pager, next"
          background
          @current-change="load"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { noticeApi } from '../api'
import { useUserStore } from '../stores/user'
import { useNoticeStore } from '../stores/notice'

const router = useRouter()
const store = useUserStore()
const noticeStore = useNoticeStore()
const rows = ref([])
const unread = ref(0)
const total = ref(0)
const page = ref(1)
const onlyUnread = ref(false)
const loading = ref(false)

const TYPE_TEXT = {
  CHANGE_SUBMITTED: '异动提交',
  CHANGE_TEACHER_PASSED: '辅导员通过',
  CHANGE_RESULT: '异动结果',
  WARNING: '学业预警',
  GRAD_APPEAL: '毕业申诉',
  GRAD_APPEAL_RESULT: '申诉结果',
  GRADUATION: '毕业审核',
  SCORE_PUBLISHED: '成绩发布'
}
const TYPE_TAG = {
  CHANGE_SUBMITTED: 'warning',
  CHANGE_TEACHER_PASSED: 'info',
  CHANGE_RESULT: 'success',
  WARNING: 'danger',
  GRAD_APPEAL: 'warning',
  GRAD_APPEAL_RESULT: 'success',
  GRADUATION: 'primary',
  SCORE_PUBLISHED: 'primary'
}
const typeText = (t) => TYPE_TEXT[t] || t
const typeTag = (t) => TYPE_TAG[t] || 'info'

async function load() {
  loading.value = true
  try {
    const res = await noticeApi.my({ page: page.value, size: 10, unreadOnly: onlyUnread.value || undefined })
    rows.value = res.records
    unread.value = res.unread
    // 左侧导航徽标 / 顶部提示条与这里共用未读数
    noticeStore.setUnread(res.unread)
    total.value = res.records.length + (page.value - 1) * 10
  } finally {
    loading.value = false
  }
}

/**
 * 通知对应的目标页面：按 refType + 当前角色拥有的权限决定。
 * 学生没有「异动审批」「学业预警」等管理页面的权限，所以异动通知进「我的异动申请」，
 * 学业预警这类没有可去页面的，只标已读不跳转。
 */
function targetName(n) {
  if (n.refType === 'CHANGE') {
    if (store.has('change:view')) return 'changes'
    if (store.has('change:apply')) return 'mine-changes'
    return null
  }
  if (n.refType === 'WARNING') {
    return store.has('warning:view') ? 'warnings' : null
  }
  if (n.refType === 'SCORE') {
    if (store.has('student:self')) return 'mine'
    if (store.has('score:view')) return 'score-board'
    return null
  }
  if (n.refType === 'GRADUATION') {
    if (store.has('graduation:audit')) return 'graduation'
    if (store.has('student:self')) return 'my-graduation'
    return null
  }
  return null
}

async function openOne(n) {
  if (n.isRead === 0) {
    await noticeApi.read(n.id)
    n.isRead = 1
    unread.value = Math.max(0, unread.value - 1)
    noticeStore.setUnread(unread.value)
  }
  const name = targetName(n)
  if (!name) return
  // 兜底：目标页面需要而当前角色没有的权限 → 只标已读，不跳转、不显示无权限页面
  const perm = router.resolve({ name }).meta?.perm
  if (perm && !store.has(perm)) return
  router.push({ name })
}

async function readAll() {
  const n = await noticeApi.readAll()
  ElMessage.success(`已标记 ${n} 条为已读`)
  // 重新拉列表会把未读数写回共享 store，导航徽标随之消失
  await load()
}

onMounted(load)
</script>

<style scoped>
.notice-item {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  padding: 12px 10px;
  border-bottom: 1px dashed var(--line, #e8eef7);
  cursor: pointer;
}
.notice-item:last-child { border-bottom: none; }
.notice-item.unread { background: #f7fbff; }
.notice-main { flex: 1; }
.notice-title { font-weight: 600; margin-bottom: 4px; }
.notice-side { display: flex; flex-direction: column; align-items: flex-end; gap: 6px; }
</style>
