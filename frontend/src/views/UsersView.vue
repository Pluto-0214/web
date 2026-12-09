<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-input v-model="query.keyword" placeholder="账号 / 姓名" clearable style="width: 180px" @keyup.enter="search" />
      <el-select v-model="query.roleCode" placeholder="全部角色" clearable style="width: 150px" @change="search">
        <el-option v-for="r in roles" :key="r.value" :label="r.label" :value="r.value" />
      </el-select>
      <el-button type="primary" @click="search">查询</el-button>
      <el-button @click="reset">重置</el-button>
      <div style="flex: 1"></div>
      <span class="tiny">密码以 BCrypt 存储，列表不返回密码；重置后统一为 123456</span>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column prop="username" label="账号" width="150" />
        <el-table-column prop="realName" label="姓名" width="120" />
        <el-table-column label="角色" width="190">
          <template #default="{ row }">
            <el-select
              :model-value="row.roleCode"
              size="small"
              :disabled="row.username === 'admin'"
              @change="(v) => changeRole(row, v)"
            >
              <el-option v-for="r in roles" :key="r.value" :label="r.label" :value="r.value" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-switch
              :model-value="row.status === 1"
              :disabled="row.username === 'admin'"
              @change="(v) => toggleStatus(row, v)"
            />
          </template>
        </el-table-column>
        <el-table-column label="失败次数" width="100">
          <template #default="{ row }">{{ row.failCount }}</template>
        </el-table-column>
        <el-table-column label="锁定至" width="160">
          <template #default="{ row }">{{ row.lockUntil || '—' }}</template>
        </el-table-column>
        <el-table-column prop="createdAt" label="创建时间" width="160" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="resetPwd(row)">重置密码</el-button>
            <el-button v-if="row.lockUntil" link @click="unlock(row)">解锁</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="display: flex; justify-content: flex-end; margin-top: 14px">
        <el-pagination
          v-model:current-page="page.current"
          v-model:page-size="page.size"
          :total="page.total"
          layout="total, prev, pager, next"
          background
          @current-change="load"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { userApi } from '../api'

const roles = [
  { value: 'ADMIN', label: '系统管理员' },
  { value: 'AFFAIRS', label: '教务管理员' },
  { value: 'TEACHER', label: '教师' },
  { value: 'STUDENT', label: '学生' }
]
const rows = ref([])
const loading = ref(false)
const query = reactive({ keyword: '', roleCode: null })
const page = reactive({ current: 1, size: 10, total: 0 })

async function load() {
  loading.value = true
  try {
    const res = await userApi.page({
      page: page.current,
      size: page.size,
      keyword: query.keyword || undefined,
      roleCode: query.roleCode || undefined
    })
    rows.value = res.records
    page.total = res.total
  } finally {
    loading.value = false
  }
}

function search() {
  page.current = 1
  load()
}

function reset() {
  query.keyword = ''
  query.roleCode = null
  search()
}

async function changeRole(row, roleCode) {
  await userApi.update(row.id, { roleCode, status: row.status })
  ElMessage.success('角色已更新')
  load()
}

async function toggleStatus(row, enabled) {
  await userApi.update(row.id, { roleCode: row.roleCode, status: enabled ? 1 : 0 })
  ElMessage.success(enabled ? '账号已启用' : '账号已禁用')
  load()
}

async function resetPwd(row) {
  await ElMessageBox.confirm(`确定把「${row.username}」的密码重置为 123456 吗？`, '重置密码', { type: 'warning' })
  await userApi.resetPassword(row.id)
  ElMessage.success('已重置为 123456')
  load()
}

async function unlock(row) {
  await userApi.unlock(row.id)
  ElMessage.success('已解除锁定')
  load()
}

onMounted(load)
</script>
