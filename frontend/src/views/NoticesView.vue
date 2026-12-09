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

const router = useRouter()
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
  WARNING: '学业预警'
}
const TYPE_TAG = {
  CHANGE_SUBMITTED: 'warning',
  CHANGE_TEACHER_PASSED: 'info',
  CHANGE_RESULT: 'success',
  WARNING: 'danger'
}
const typeText = (t) => TYPE_TEXT[t] || t
const typeTag = (t) => TYPE_TAG[t] || 'info'

async function load() {
  loading.value = true
  try {
    const res = await noticeApi.my({ page: page.value, size: 10, unreadOnly: onlyUnread.value || undefined })
    rows.value = res.records
    unread.value = res.unread
    total.value = res.records.length + (page.value - 1) * 10
  } finally {
    loading.value = false
  }
}

async function openOne(n) {
  if (n.isRead === 0) {
    await noticeApi.read(n.id)
    n.isRead = 1
    unread.value = Math.max(0, unread.value - 1)
  }
  // 点异动类通知直接跳到对应的审批/申请页
  if (n.refType === 'CHANGE') {
    router.push({ name: 'changes' })
  } else if (n.refType === 'WARNING') {
    router.push({ name: 'warnings' })
  }
}

async function readAll() {
  const n = await noticeApi.readAll()
  ElMessage.success(`已标记 ${n} 条为已读`)
  load()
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
