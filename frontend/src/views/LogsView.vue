<template>
  <div>
    <div class="card panel" style="display: flex; gap: 10px; flex-wrap: wrap; align-items: center">
      <el-input v-model="query.username" placeholder="账号" clearable style="width: 150px" @keyup.enter="search" />
      <el-input v-model="query.action" placeholder="动作，如 修改学籍" clearable style="width: 180px" @keyup.enter="search" />
      <el-date-picker v-model="range" type="daterange" value-format="YYYY-MM-DD" start-placeholder="开始日期" end-placeholder="结束日期" style="width: 260px" />
      <el-button type="primary" @click="search">查询</el-button>
      <el-button @click="reset">重置</el-button>
      <div style="flex: 1"></div>
      <span class="tiny">登录与所有新增/修改/删除/审批/导出操作都会记录</span>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column prop="createdAt" label="时间" width="170" />
        <el-table-column prop="username" label="账号" width="130" />
        <el-table-column prop="action" label="动作" width="150" />
        <el-table-column prop="detail" label="参数" min-width="340" show-overflow-tooltip />
        <el-table-column prop="ip" label="IP" width="140" />
      </el-table>

      <div style="display: flex; justify-content: flex-end; margin-top: 14px">
        <el-pagination
          v-model:current-page="page.current"
          v-model:page-size="page.size"
          :total="page.total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          background
          @current-change="load"
          @size-change="search"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { logApi } from '../api'

const rows = ref([])
const loading = ref(false)
const range = ref(null)
const query = reactive({ username: '', action: '' })
const page = reactive({ current: 1, size: 20, total: 0 })

async function load() {
  loading.value = true
  try {
    const res = await logApi.page({
      page: page.current,
      size: page.size,
      username: query.username || undefined,
      action: query.action || undefined,
      from: range.value ? range.value[0] : undefined,
      to: range.value ? range.value[1] : undefined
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
  query.username = ''
  query.action = ''
  range.value = null
  search()
}

onMounted(load)
</script>
