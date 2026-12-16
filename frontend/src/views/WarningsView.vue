<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-select v-model="semester" placeholder="选择学期" style="width: 170px">
        <el-option v-for="s in meta.semesters" :key="s" :label="s" :value="s" />
      </el-select>
      <el-button v-if="store.has('warning:manage')" type="warning" :loading="running" @click="generate">重新生成预警</el-button>
      <div style="flex: 1"></div>
      <el-select v-model="query.status" placeholder="全部状态" clearable style="width: 130px" @change="search">
        <el-option label="未处理" value="未处理" />
        <el-option label="已处理" value="已处理" />
      </el-select>
      <el-select v-model="query.type" placeholder="全部类型" clearable style="width: 130px" @change="search">
        <el-option label="成绩预警" value="成绩预警" />
        <el-option label="学分预警" value="学分预警" />
      </el-select>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column label="学生" width="150">
          <template #default="{ row }">
            <div style="font-weight: 600">{{ row.studentName }}</div>
            <div class="tiny">{{ row.studentNo }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="className" label="班级" width="130" />
        <el-table-column prop="semester" label="学期" width="130" />
        <el-table-column label="类型" width="120">
          <template #default="{ row }">
            <el-tag :type="row.warningType === '成绩预警' ? 'warning' : 'danger'" effect="light" round>
              {{ row.warningType }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="detail" label="预警说明" min-width="300" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === '已处理' ? 'success' : 'info'" effect="plain" round>{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="createdAt" label="生成时间" width="160" />
        <el-table-column label="处理人" width="110">
          <template #default="{ row }">{{ row.handledBy || '—' }}</template>
        </el-table-column>
        <el-table-column label="处理时间" width="160">
          <template #default="{ row }">{{ row.handledAt || '—' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === '未处理' && store.has('warning:manage')" link type="primary" @click="openHandle(row)">
              标记处理
            </el-button>
            <el-tooltip v-else-if="row.handleNote" :content="row.handleNote" placement="top">
              <span class="tiny">处理说明</span>
            </el-tooltip>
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

    <el-dialog v-model="handleVisible" title="处理学业预警" width="520px">
      <el-descriptions :column="1" border size="small">
        <el-descriptions-item label="学生">{{ current?.studentName }}（{{ current?.studentNo }}）</el-descriptions-item>
        <el-descriptions-item label="类型">{{ current?.warningType }}</el-descriptions-item>
        <el-descriptions-item label="说明">{{ current?.detail }}</el-descriptions-item>
      </el-descriptions>
      <el-form style="margin-top: 14px" label-width="90px">
        <el-form-item label="处理说明">
          <el-input v-model="handleNote" type="textarea" :rows="3" placeholder="例如：已约谈学生，安排补考" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="handleVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="confirmHandle">确认处理</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { metaApi, warningApi } from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const meta = reactive({ semesters: [] })
const semester = ref('')
const query = reactive({ status: null, type: null })
const rows = ref([])
const loading = ref(false)
const running = ref(false)
const saving = ref(false)
const handleVisible = ref(false)
const handleNote = ref('')
const current = ref(null)
const page = reactive({ current: 1, size: 10, total: 0 })

async function load() {
  loading.value = true
  try {
    const res = await warningApi.page({
      page: page.current,
      size: page.size,
      status: query.status || undefined,
      type: query.type || undefined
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

async function generate() {
  if (!semester.value) return ElMessage.warning('请选择学期')
  running.value = true
  try {
    const created = await warningApi.generate(semester.value)
    ElMessage.success(`已按规则生成 ${created} 条预警`)
    search()
  } finally {
    running.value = false
  }
}

function openHandle(row) {
  current.value = row
  handleNote.value = ''
  handleVisible.value = true
}

async function confirmHandle() {
  saving.value = true
  try {
    await warningApi.handle(current.value.id, handleNote.value)
    ElMessage.success('已处理并记录处理人')
    handleVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  const m = await metaApi.load()
  meta.semesters = m.semesters
  semester.value = m.semesters[0] || ''
  load()
})
</script>
