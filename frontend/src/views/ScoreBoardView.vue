<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-input v-model="query.keyword" placeholder="学号 / 姓名" clearable style="width: 180px" @keyup.enter="search" />
      <el-select v-model="query.classId" placeholder="全部班级" clearable style="width: 160px" @change="search">
        <el-option v-for="c in classes" :key="c.id" :label="c.label" :value="c.id" />
      </el-select>
      <el-button type="primary" @click="search">查询</el-button>
      <el-button v-if="store.isAffairs()" type="warning" @click="importVisible = true">批量导入成绩</el-button>
      <div style="flex: 1"></div>
      <span class="tiny">{{ store.roleCode === 'COUNSELOR' ? '只显示本班学生' : '可查看全部学生' }}</span>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column prop="studentNo" label="学号" width="140" />
        <el-table-column prop="studentName" label="姓名" width="110" />
        <el-table-column prop="className" label="班级" width="130" />
        <el-table-column prop="courseName" label="课程" />
        <el-table-column prop="semester" label="学期" width="140" />
        <el-table-column prop="totalScore" label="成绩" width="90" />
        <el-table-column prop="gradePoint" label="绩点" width="90" />
        <el-table-column label="结果" width="100">
          <template #default="{ row }">
            <el-tag :type="row.isPass === 1 ? 'success' : 'danger'" effect="light" round>
              {{ row.isPass === 1 ? '通过' : '未通过' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>

      <div style="display: flex; justify-content: flex-end; margin-top: 14px">
        <el-pagination
          v-model:current-page="page.current"
          :page-size="page.size"
          :total="page.total"
          layout="total, prev, pager, next"
          background
          @current-change="load"
        />
      </div>
    </div>

    <ImportDialog v-model="importVisible" type="scores" @done="search" />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { metaApi, scoreApi } from '../api'
import ImportDialog from '../components/ImportDialog.vue'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const rows = ref([])
const classes = ref([])
const loading = ref(false)
const query = reactive({ keyword: '', classId: null })
const importVisible = ref(false)
const page = reactive({ current: 1, size: 10, total: 0 })

async function load() {
  loading.value = true
  try {
    const res = await scoreApi.page({
      page: page.current,
      size: page.size,
      keyword: query.keyword || undefined,
      classId: query.classId || undefined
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

onMounted(async () => {
  const m = await metaApi.load()
  classes.value = m.classes
  load()
})
</script>
