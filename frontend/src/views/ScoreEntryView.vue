<template>
  <div>
    <div class="card panel" style="display: flex; gap: 12px; align-items: center; flex-wrap: wrap">
      <span>选择课程</span>
      <el-select v-model="courseId" style="width: 240px" placeholder="我所教的课程" @change="load">
        <el-option v-for="c in courses" :key="c.id" :label="c.label" :value="c.id" />
      </el-select>
      <el-button type="warning" @click="openCreate">+ 新增成绩</el-button>
      <span class="tiny">录分表只显示修读本课程的学生（按培养方案）；只显示学号与分数，不含姓名、班级与联系方式；每次改分都会留痕</span>
    </div>

    <div class="card panel" style="margin-top: 14px" v-loading="loading">
      <el-empty v-if="!rows.length" description="请选择课程，或该课程暂无成绩记录" />
      <el-table v-else :data="rows" stripe>
        <el-table-column prop="studentNo" label="学号" width="160" />
        <el-table-column prop="semester" label="学期" width="150" />
        <el-table-column label="总评成绩" width="200">
          <template #default="{ row }">
            <el-input-number v-model="row.totalScore" :min="0" :max="100" :precision="1" size="small" controls-position="right" />
          </template>
        </el-table-column>
        <el-table-column label="绩点" width="90">
          <template #default="{ row }">{{ row.gradePoint == null ? '—' : row.gradePoint }}</template>
        </el-table-column>
        <el-table-column label="结果" width="90">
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
        <el-table-column label="操作" width="210">
          <template #default="{ row }">
            <el-button link type="primary" @click="save(row)">保存</el-button>
            <el-button link @click="openLogs(row)">修改记录</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="createVisible" title="新增成绩" width="520px">
      <el-form :model="createForm" label-width="80px">
        <el-form-item label="课程">
          <el-select v-model="createForm.courseId" style="width: 100%" @change="loadCreateStudents">
            <el-option v-for="c in courses" :key="c.id" :label="c.label" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="学号">
          <el-select v-model="createForm.studentNo" filterable placeholder="选择修读本课程的学生（按学号）" style="width: 100%">
            <el-option v-for="no in createStudents" :key="no" :label="no" :value="no" />
          </el-select>
          <div class="tiny" style="width: 100%; margin-top: 4px">只列出培养方案内修读本课程的学生；未修读本课程的学生不会出现</div>
        </el-form-item>
        <el-form-item label="学期">
          <el-input v-model="createForm.semester" placeholder="如 2025-2026-1" />
        </el-form-item>
        <el-form-item label="总评成绩">
          <el-input-number v-model="createForm.totalScore" :min="0" :max="100" :precision="1" />
        </el-form-item>
        <el-form-item label="考试类型">
          <el-radio-group v-model="createForm.examType">
            <el-radio-button label="正考" />
            <el-radio-button label="补考" />
            <el-radio-button label="重修" />
            <el-radio-button label="缓考" />
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveCreate">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="logVisible" title="成绩修改记录" width="640px">
      <el-empty v-if="!logs.length" description="这条成绩还没有修改记录" />
      <el-table v-else :data="logs" size="small">
        <el-table-column prop="createdAt" label="时间" width="150" />
        <el-table-column prop="operator" label="操作人" width="100" />
        <el-table-column label="动作" width="80">
          <template #default="{ row }">{{ actionText(row.action) }}</template>
        </el-table-column>
        <el-table-column label="旧值" width="80">
          <template #default="{ row }">{{ row.oldScore == null ? '—' : row.oldScore }}</template>
        </el-table-column>
        <el-table-column prop="newScore" label="新值" width="80" />
        <el-table-column prop="semester" label="学期" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { scoreApi } from '../api'

const courses = ref([])
const courseId = ref(null)
const rows = ref([])
const loading = ref(false)
const saving = ref(false)
const createVisible = ref(false)
const createForm = reactive({ courseId: null, studentNo: '', semester: '', totalScore: 60, examType: '正考' })
const createStudents = ref([])
const logVisible = ref(false)
const logs = ref([])

const actionText = (a) => ({ UPDATE: '修改', CREATE: '新增', DELETE: '删除' }[a] || a)

async function load() {
  if (!courseId.value) return
  loading.value = true
  try {
    rows.value = await scoreApi.entry(courseId.value)
  } finally {
    loading.value = false
  }
}

async function save(row) {
  if (row.totalScore == null) return ElMessage.warning('请填写成绩')
  const res = await scoreApi.save(row.scoreId, row.totalScore)
  row.gradePoint = res.gradePoint
  row.isPass = res.isPass
  ElMessage.success(`学号 ${row.studentNo} 已保存：${res.totalScore} 分，绩点 ${res.gradePoint}`)
}

async function loadCreateStudents() {
  createForm.studentNo = ''
  createStudents.value = createForm.courseId ? await scoreApi.students(createForm.courseId) : []
}

async function openCreate() {
  Object.assign(createForm, { courseId: courseId.value, studentNo: '', semester: '', totalScore: 60, examType: '正考' })
  createVisible.value = true
  await loadCreateStudents()
}

async function saveCreate() {
  if (!createForm.studentNo) return ElMessage.warning('请选择学号')
  saving.value = true
  try {
    await scoreApi.create({ ...createForm })
    ElMessage.success('已新增成绩')
    createVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`确定删除学号 ${row.studentNo} 的这条成绩吗？`, '删除成绩', { type: 'warning' })
  await scoreApi.remove(row.scoreId)
  ElMessage.success('已删除')
  load()
}

async function openLogs(row) {
  logs.value = await scoreApi.logs(row.scoreId)
  logVisible.value = true
}

onMounted(async () => {
  courses.value = await scoreApi.courses()
  if (courses.value.length) {
    courseId.value = courses.value[0].id
    load()
  }
})
</script>
