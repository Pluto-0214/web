<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-select v-model="form.majorId" placeholder="专业" style="width: 200px">
        <el-option v-for="m in meta.majors" :key="m.id" :label="m.label" :value="m.id" />
      </el-select>
      <el-select v-model="form.grade" style="width: 120px">
        <el-option :label="'2023 级'" :value="2023" />
        <el-option :label="'2024 级'" :value="2024" />
      </el-select>
      <el-button type="warning" :loading="running" @click="batch">批量预审</el-button>
      <el-button :loading="exporting" @click="exportExcel">导出 Excel</el-button>
      <div style="flex: 1"></div>
      <el-select v-model="result" placeholder="全部结论" clearable style="width: 130px" @change="search">
        <el-option label="通过" value="PASS" />
        <el-option label="未通过" value="FAIL" />
      </el-select>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <div class="panel-head" style="margin-bottom: 6px">
        <h3 style="font-size: 13.5px">判定规则</h3>
        <span class="script">4 rules</span>
      </div>
      <div class="tiny" style="margin-bottom: 12px; line-height: 1.9">
        ① 已修总学分 ≥ 方案总学分　② 必修学分达标　③ 选修学分达标　④ 平均绩点 ≥ 方案最低绩点（默认 2.00）。四条全部满足才判「通过」。
      </div>

      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column prop="studentNo" label="学号" width="120" />
        <el-table-column prop="studentName" label="姓名" width="110" />
        <el-table-column label="专业" min-width="180">
          <template #default="{ row }">
            <div>{{ row.majorName }}</div>
            <div class="tiny">{{ row.grade }} 级</div>
          </template>
        </el-table-column>
        <el-table-column label="结论" width="100">
          <template #default="{ row }">
            <el-tag :type="row.result === 'PASS' ? 'success' : 'danger'" effect="light" round>
              {{ row.result === 'PASS' ? '通过' : '未通过' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="已修学分" width="100">
          <template #default="{ row }">{{ dash(row.totalCredit) }}</template>
        </el-table-column>
        <el-table-column label="GPA" width="80">
          <template #default="{ row }">{{ dash(row.gpa) }}</template>
        </el-table-column>
        <el-table-column label="未通过原因" min-width="260">
          <template #default="{ row }">
            <span class="tiny">{{ dash(row.failReason) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="auditTime" label="审核时间" width="160" />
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

    <div class="card panel" style="margin-top: 14px">
      <div style="display: flex; align-items: center; margin-bottom: 10px">
        <h3 style="margin: 0">预审申诉处理</h3>
        <span class="tiny" style="margin-left: auto">学生对未通过原因有异议时提交，回复会推送到学生通知中心</span>
      </div>
      <el-table :data="appeals" v-loading="appealLoading" stripe>
        <el-table-column prop="createdAt" label="提交时间" width="160" />
        <el-table-column label="学生" width="150">
          <template #default="{ row }">
            <div>{{ row.studentName }}</div>
            <div class="tiny">{{ row.studentNo }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="申诉理由" min-width="240" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === '待处理' ? 'warning' : (row.status === '已受理' ? 'success' : 'danger')" effect="light" round>
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="reply" label="回复" min-width="200" show-overflow-tooltip />
        <el-table-column label="操作" width="110" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === '待处理'" link type="primary" @click="openAppeal(row)">处理</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div style="display: flex; justify-content: flex-end; margin-top: 14px">
        <el-pagination
          v-model:current-page="appealPage.current"
          :page-size="appealPage.size"
          :total="appealPage.total"
          layout="total, prev, pager, next"
          background
          @current-change="loadAppeals"
        />
      </div>
    </div>

    <el-dialog v-model="appealVisible" title="处理预审申诉" width="560px">
      <el-descriptions :column="1" border size="small">
        <el-descriptions-item label="学生">{{ appealCurrent?.studentName }}（{{ appealCurrent?.studentNo }}）</el-descriptions-item>
        <el-descriptions-item label="申诉理由">{{ appealCurrent?.reason }}</el-descriptions-item>
      </el-descriptions>
      <el-form style="margin-top: 14px" label-width="80px">
        <el-form-item label="处理结果">
          <el-radio-group v-model="appealForm.status">
            <el-radio-button label="已受理">已受理</el-radio-button>
            <el-radio-button label="已驳回">已驳回</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="回复">
          <el-input v-model="appealForm.reply" type="textarea" :rows="3" placeholder="回复内容会推送给学生" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="appealVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="confirmAppeal">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { exportApi, graduationApi, metaApi } from '../api'
import { dash } from '../utils/format'
import { saveBlobResponse } from '../utils/download'

const meta = reactive({ majors: [] })
const form = reactive({ majorId: 1, grade: 2023 })
const result = ref(null)
const rows = ref([])
const loading = ref(false)
const running = ref(false)
const page = reactive({ current: 1, size: 10, total: 0 })
const exporting = ref(false)
const appeals = ref([])
const appealLoading = ref(false)
const appealPage = reactive({ current: 1, size: 5, total: 0 })
const appealVisible = ref(false)
const appealForm = reactive({ status: '已受理', reply: '' })
const appealCurrent = ref(null)
const saving = ref(false)

async function loadAppeals() {
  appealLoading.value = true
  try {
    const res = await graduationApi.appealPage({ page: appealPage.current, size: appealPage.size })
    appeals.value = res.records
    appealPage.total = res.total
  } finally {
    appealLoading.value = false
  }
}

function openAppeal(row) {
  appealCurrent.value = row
  appealForm.status = '已受理'
  appealForm.reply = ''
  appealVisible.value = true
}

async function confirmAppeal() {
  if (!appealForm.reply.trim()) return ElMessage.warning('请填写回复内容')
  saving.value = true
  try {
    await graduationApi.handleAppeal(appealCurrent.value.id, { ...appealForm })
    ElMessage.success('已处理并通知学生')
    appealVisible.value = false
    loadAppeals()
  } finally {
    saving.value = false
  }
}

async function load() {
  loading.value = true
  try {
    const res = await graduationApi.page({ page: page.current, size: page.size, result: result.value || undefined })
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

async function batch() {
  running.value = true
  try {
    const r = await graduationApi.batch(form.majorId, form.grade)
    ElMessage.success(`预审完成：共 ${r.total} 人，通过 ${r.pass}，未通过 ${r.fail}`)
    search()
  } finally {
    running.value = false
  }
}

async function exportExcel() {
  exporting.value = true
  try {
    const res = await exportApi.graduation({ result: result.value || undefined })
    saveBlobResponse(res, '毕业审核结果.xlsx')
    ElMessage.success('已开始下载')
  } finally {
    exporting.value = false
  }
}

onMounted(async () => {
  const m = await metaApi.load()
  meta.majors = m.majors
  if (m.majors.length) form.majorId = m.majors[0].id
  load()
  loadAppeals()
})
</script>
