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
        <el-button type="success" @click="publish(true)">发布所选课程</el-button>
        <el-button @click="publish(false)">取消发布</el-button>
      </template>
      <span v-if="!store.has('score:publish')" class="tiny">{{ store.roleCode === 'COUNSELOR' ? '只显示本班学生' : '可查看全部学生' }}</span>
    </div>
    <div v-if="store.has('score:publish')" class="tiny" style="margin-top: 8px; padding-left: 4px">
      发布方式：只有少量未发布成绩时，直接点成绩行「未发布」旁的「发布」；批量发布请先在左侧选课程、右侧选学期再点「发布所选课程」。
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
        <el-table-column label="发布" width="160">
          <template #default="{ row }">
            <el-tag :type="row.published === 1 ? 'success' : 'info'" effect="plain" round>
              {{ row.published === 1 ? '已发布' : '未发布' }}
            </el-tag>
            <el-button v-if="row.published !== 1 && store.has('score:publish')" link type="primary"
                       style="margin-left: 6px" @click="publishRow(row)">发布</el-button>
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
  if (!query.courseId) return ElMessage.warning('请先在左侧「课程」筛选中选择要操作的课程')
  if (!publishSemester.value) return ElMessage.warning('请选择右侧的发布学期')
  const n = await scoreApi.publish({ courseId: query.courseId, semester: publishSemester.value, published: flag })
  if (!n) {
    ElMessage.warning(flag
      ? '该课程在所选学期没有未发布的成绩，请检查左侧课程与右侧发布学期是否与要发布的成绩一致'
      : '该课程在所选学期没有已发布的成绩，请检查课程与发布学期')
  } else if (flag) {
    ElMessage.success(`已发布 ${n} 条成绩，学生端现在可见，已通知对应学生`)
  } else {
    ElMessage.success(`已取消发布 ${n} 条成绩`)
  }
  load()
}

/** 行内发布单条未发布成绩（只有几条未发布时最方便） */
async function publishRow(row) {
  await scoreApi.publishOne(row.scoreId)
  ElMessage.success(`已发布：${row.studentName}《${row.courseName}》${row.semester}，已通知学生`)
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
