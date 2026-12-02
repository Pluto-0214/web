<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-select v-model="query.status" placeholder="全部状态" clearable style="width: 140px" @change="search">
        <el-option v-for="(v, k) in statusOptions" :key="k" :label="v" :value="k" />
      </el-select>
      <el-select v-model="query.changeType" placeholder="全部类型" clearable style="width: 140px" @change="search">
        <el-option v-for="t in meta.changeTypes" :key="t" :label="t" :value="t" />
      </el-select>
      <el-button type="primary" @click="search">筛选</el-button>
      <div style="flex: 1"></div>
      <span class="tiny">状态机：草稿 → 待审核 → 通过 / 驳回 → 归档</span>
      <el-button type="warning" @click="openApply">+ 新建申请</el-button>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column label="单号" width="90">
          <template #default="{ row }">#{{ String(row.id).padStart(3, '0') }}</template>
        </el-table-column>
        <el-table-column label="学生" width="150">
          <template #default="{ row }">
            <div style="font-weight: 600">{{ row.studentName }}</div>
            <div class="tiny">{{ row.studentNo }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="className" label="班级" width="130" />
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag effect="plain" round>{{ row.changeType }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" effect="light" round>{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="applyTime" label="申请时间" width="160" />
        <el-table-column label="审核人" width="120">
          <template #default="{ row }">{{ dash(row.auditBy) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openView(row)">查看</el-button>
            <el-button v-if="row.status === 'DRAFT'" link @click="submit(row)">提交</el-button>
            <el-button v-if="row.status === 'PENDING' && store.has('change:audit')" link type="warning" @click="openAudit(row)">审核</el-button>
            <el-button v-if="row.status === 'APPROVED'" link @click="archive(row)">归档</el-button>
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

    <!-- 新建申请 -->
    <el-dialog v-model="applyVisible" title="新建异动申请" width="620px">
      <el-form :model="applyForm" label-width="90px">
        <el-form-item label="申请学生">
          <el-select v-model="applyForm.studentId" filterable style="width: 100%" placeholder="按学号或姓名搜索">
            <el-option
              v-for="s in students"
              :key="s.id"
              :label="`${s.studentNo} ${s.name}（${s.className}）`"
              :value="s.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="异动类型">
          <el-radio-group v-model="applyForm.changeType">
            <el-radio-button v-for="t in meta.changeTypes" :key="t" :label="t">{{ t }}</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="申请原因">
          <el-input v-model="applyForm.reason" type="textarea" :rows="3" placeholder="至少 6 个字，便于教务审核" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="applyVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveApply">保存草稿</el-button>
      </template>
    </el-dialog>

    <!-- 审核 -->
    <el-dialog v-model="auditVisible" :title="`审核异动申请 #${String(current?.id || '').padStart(3, '0')}`" width="620px">
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="学生">{{ current?.studentName }}（{{ current?.studentNo }}）</el-descriptions-item>
        <el-descriptions-item label="类型">{{ current?.changeType }}</el-descriptions-item>
        <el-descriptions-item label="申请时间">{{ current?.applyTime }}</el-descriptions-item>
        <el-descriptions-item label="版本号">v{{ current?.version }}</el-descriptions-item>
        <el-descriptions-item label="申请原因" :span="2">{{ current?.reason }}</el-descriptions-item>
      </el-descriptions>
      <el-form style="margin-top: 16px" label-width="90px">
        <el-form-item label="审核结论">
          <el-radio-group v-model="auditForm.result">
            <el-radio-button label="APPROVED">通过（回写学籍状态）</el-radio-button>
            <el-radio-button label="REJECTED">驳回（必须写意见）</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="审核意见">
          <el-input v-model="auditForm.opinion" type="textarea" :rows="3" placeholder="通过可留空；驳回必填" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="auditVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="confirmAudit">提交审核</el-button>
      </template>
    </el-dialog>

    <!-- 查看 -->
    <el-dialog v-model="viewVisible" title="异动申请详情" width="560px">
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="学生">{{ current?.studentName }}</el-descriptions-item>
        <el-descriptions-item label="班级">{{ current?.className }}</el-descriptions-item>
        <el-descriptions-item label="类型">{{ current?.changeType }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ statusText(current?.status) }}</el-descriptions-item>
        <el-descriptions-item label="申请时间">{{ current?.applyTime }}</el-descriptions-item>
        <el-descriptions-item label="审核人">{{ dash(current?.auditBy) }}</el-descriptions-item>
        <el-descriptions-item label="审核时间">{{ dash(current?.auditTime) }}</el-descriptions-item>
        <el-descriptions-item label="归档时间">{{ dash(current?.archiveTime) }}</el-descriptions-item>
        <el-descriptions-item label="申请原因" :span="2">{{ current?.reason }}</el-descriptions-item>
        <el-descriptions-item label="审核意见" :span="2">{{ dash(current?.auditOpinion) }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { changeApi, metaApi, studentApi } from '../api'
import { useUserStore } from '../stores/user'
import { changeStatusClass, changeStatusText, dash } from '../utils/format'

const store = useUserStore()
const meta = reactive({ changeTypes: [] })
const rows = ref([])
const loading = ref(false)
const saving = ref(false)
const query = reactive({ status: null, changeType: null })
const page = reactive({ current: 1, size: 10, total: 0 })

const statusOptions = { DRAFT: '草稿', PENDING: '待审核', APPROVED: '已通过', REJECTED: '已驳回', ARCHIVED: '已归档' }
const statusText = changeStatusText
const TYPE = { DRAFT: 'info', PENDING: 'warning', APPROVED: 'success', REJECTED: 'danger', ARCHIVED: 'primary' }
const statusType = (s) => TYPE[s] || 'info'

const applyVisible = ref(false)
const applyForm = reactive({ studentId: null, changeType: '休学', reason: '' })
const students = ref([])

const auditVisible = ref(false)
const auditForm = reactive({ result: 'APPROVED', opinion: '' })
const viewVisible = ref(false)
const current = ref(null)

async function load() {
  loading.value = true
  try {
    const res = await changeApi.page({
      page: page.current,
      size: page.size,
      status: query.status || undefined,
      changeType: query.changeType || undefined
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

async function openApply() {
  const res = await studentApi.page({ page: 1, size: 100 })
  students.value = res.records
  Object.assign(applyForm, { studentId: null, changeType: meta.changeTypes[0] || '休学', reason: '' })
  applyVisible.value = true
}

async function saveApply() {
  if (!applyForm.studentId) return ElMessage.warning('请选择申请学生')
  if ((applyForm.reason || '').trim().length < 6) return ElMessage.warning('申请原因至少 6 个字')
  saving.value = true
  try {
    await changeApi.apply(applyForm)
    ElMessage.success('已保存为草稿，可点「提交」进入审批')
    applyVisible.value = false
    search()
  } finally {
    saving.value = false
  }
}

async function submit(row) {
  await changeApi.submit(row.id)
  ElMessage.success('已提交审批')
  load()
}

async function openAudit(row) {
  current.value = await changeApi.detail(row.id)
  auditForm.result = 'APPROVED'
  auditForm.opinion = ''
  auditVisible.value = true
}

async function confirmAudit() {
  saving.value = true
  try {
    await changeApi.audit(current.value.id, {
      result: auditForm.result,
      opinion: auditForm.opinion,
      version: current.value.version
    })
    ElMessage.success(auditForm.result === 'APPROVED' ? '已通过，学籍状态已同步' : '已驳回')
    auditVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function archive(row) {
  await ElMessageBox.confirm('归档后不可再修改，确定吗？', '归档确认', { type: 'warning' })
  await changeApi.archive(row.id)
  ElMessage.success('已归档')
  load()
}

async function openView(row) {
  current.value = row
  viewVisible.value = true
}

onMounted(async () => {
  const m = await metaApi.load()
  meta.changeTypes = m.changeTypes
  load()
})
</script>
