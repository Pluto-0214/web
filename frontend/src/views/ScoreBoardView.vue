<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-input v-model="query.keyword" placeholder="学号 / 姓名" clearable style="width: 160px" @keyup.enter="search" />
      <el-select v-model="query.classId" placeholder="全部班级" clearable style="width: 150px" @change="search">
        <el-option v-for="c in classes" :key="c.id" :label="c.label" :value="c.id" />
      </el-select>
      <el-select v-model="query.courseId" placeholder="全部课程" clearable filterable style="width: 170px" @change="search">
        <el-option v-for="c in courses" :key="c.id" :label="c.label" :value="c.id" />
      </el-select>
      <el-button type="primary" @click="search">查询</el-button>
      <el-button v-if="store.has('score:publish')" type="warning" @click="importVisible = true">批量导入成绩</el-button>
      <div style="flex: 1"></div>
      <template v-if="store.has('score:publish')">
        <el-select v-model="publishSemester" placeholder="发布学期" style="width: 150px">
          <el-option v-for="s in semesters" :key="s" :label="s" :value="s" />
        </el-select>
        <el-button type="success" :disabled="!query.courseId || !publishSemester" @click="publish(true)">发布所选课程</el-button>
        <el-button :disabled="!query.courseId || !publishSemester" @click="publish(false)">取消发布</el-button>
      </template>
      <span v-if="!store.has('score:publish')" class="tiny">{{ store.roleCode === 'COUNSELOR' ? '只显示本班学生' : '可查看全部学生' }}</span>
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
        <el-table-column label="发布" width="100">
          <template #default="{ row }">
            <el-tag :type="row.published === 1 ? 'success' : 'info'" effect="plain" round>
              {{ row.published === 1 ? '已发布' : '未发布' }}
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
import { ElMessage } from 'element-plus'
import { metaApi, scoreApi } from '../api'
import ImportDialog from '../components/ImportDialog.vue'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const rows = ref([])
const classes = ref([])
const courses = ref([])
const semesters = ref([])
const loading = ref(false)
const importVisible = ref(false)
const publishSemester = ref('')
const query = reactive({ keyword: '', classId: null, courseId: null })
const page = reactive({ current: 1, size: 10, total: 0 })

async function load() {
  loading.value = true
  try {
    const res = await scoreApi.page({
      page: page.current,
      size: page.size,
      keyword: query.keyword || undefined,
      classId: query.classId || undefined,
      courseId: query.courseId || undefined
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

async function publish(flag) {
  const n = await scoreApi.publish({ courseId: query.courseId, semester: publishSemester.value, published: flag })
  ElMessage.success(flag ? `已发布 ${n} 条成绩，学生端现在可见` : `已取消发布 ${n} 条成绩`)
  load()
}

onMounted(async () => {
  const m = await metaApi.load()
  classes.value = m.classes
  courses.value = m.courses || []
  semesters.value = m.semesters || []
  publishSemester.value = semesters.value[0] || ''
  load()
})
</script>
