<template>
  <div>
    <div class="card panel" style="display: flex; gap: 12px; align-items: center">
      <span>选择课程</span>
      <el-select v-model="courseId" style="width: 260px" placeholder="我所教的课程" @change="load">
        <el-option v-for="c in courses" :key="c.id" :label="c.label" :value="c.id" />
      </el-select>
      <span class="tiny">只显示学号与分数，不含姓名、班级与联系方式（隐私要求）</span>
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
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button link type="primary" @click="save(row)">保存</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { scoreApi } from '../api'

const courses = ref([])
const courseId = ref(null)
const rows = ref([])
const loading = ref(false)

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

onMounted(async () => {
  courses.value = await scoreApi.courses()
  if (courses.value.length) {
    courseId.value = courses.value[0].id
    load()
  }
})
</script>
