<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-select v-model="query.status" placeholder="全部状态" clearable style="width: 170px" @change="search">
        <el-option v-for="(v, k) in statusOptions" :key="k" :label="v" :value="k" />
      </el-select>
      <el-select v-model="query.changeType" placeholder="全部类型" clearable style="width: 130px" @change="search">
        <el-option v-for="t in meta.changeTypes" :key="t" :label="t" :value="t" />
      </el-select>
      <el-input v-model="query.keyword" placeholder="学号 / 姓名" clearable style="width: 160px" @keyup.enter="search" />
      <el-button type="primary" @click="search">筛选</el-button>
      <div style="flex: 1"></div>
      <span class="tiny">
        {{ store.roleCode === 'COUNSELOR' ? '只显示本班学生的申请' : '流程：提交 → 辅导员审核 → 院系教务终审 → 归档' }}
      </span>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column label="单号" width="80">
          <template #default="{ row }">#{{ String(row.id).padStart(3, '0') }}</template>
        </el-table-column>
        <el-table-column label="学生" width="150">
          <template #default="{ row }">
            <div style="font-weight: 600">{{ row.studentName }}</div>
            <div class="tiny">{{ row.studentNo }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="className" label="班级" width="120" />
        <el-table-column prop="changeType" label="类型" width="90" />
        <el-table-column label="状态" width="150">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" effect="light" round>{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="applyTime" label="申请时间" width="150" />
        <el-table-column label="辅导员" width="130">
          <template #default="{ row }">{{ dash(row.teacherAuditor) }}</template>
        </el-table-column>
        <el-table-column label="院系教务" width="110">
          <template #default="{ row }">{{ dash(row.auditBy) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openView(row)">查看</el-button>
            <el-button
              v-if="row.status === 'PENDING_TEACHER' && store.has('change:teacher_audit')"
              link
              type="warning"
              @click="openAudit(row, 'teacher')"
            >
              辅导员审核
            </el-button>
            <el-button
              v-if="row.status === 'PENDING_AFFAIRS' && store.has('change:audit')"
              link
              type="warning"
              @click="openAudit(row, 'affairs')"
            >
              院系教务终审
            </el-button>
            <el-button
              v-if="row.status === 'APPROVED' && store.has('change:archive')"
              link
              @click="archive(row)"
            >
              归档
            </el-button>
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

    <!-- 审核弹窗：辅导员 / 院系教务共用，按钮文案与接口不同 -->
    <el-dialog v-model="auditVisible" :title="auditRole === 'teacher' ? '辅导员审核' : '院系教务终审'" width="620px">
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="学生">{{ current?.studentName }}（{{ current?.studentNo }}）</el-descriptions-item>
        <el-descriptions-item label="班级">{{ current?.className }}</el-descriptions-item>
        <el-descriptions-item label="类型">{{ current?.changeType }}</el-descriptions-item>
        <el-descriptions-item label="版本号">v{{ current?.version }}</el-descriptions-item>
        <el-descriptions-item label="申请原因" :span="2">{{ current?.reason }}</el-descriptions-item>
      </el-descriptions>
      <el-form style="margin-top: 16px" label-width="90px">
        <el-form-item label="审核结论">
          <el-radio-group v-model="auditForm.result">
            <el-radio-button label="APPROVED">
              {{ auditRole === 'teacher' ? '同意，转院系教务' : '通过，回写学籍状态' }}
            </el-radio-button>
            <el-radio-button label="REJECTED">驳回（必须写意见）</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="审核意见">
          <el-input v-model="auditForm.opinion" type="textarea" :rows="3" placeholder="通过可留空；驳回必填" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="auditVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="confirmAudit">提交</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="viewVisible" title="申请详情" width="600px">
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="学生">{{ current?.studentName }}（{{ current?.studentNo }}）</el-descriptions-item>
        <el-descriptions-item label="班级">{{ current?.className }}</el-descriptions-item>
        <el-descriptions-item label="类型">{{ current?.changeType }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ statusText(current?.status) }}</el-descriptions-item>
        <el-descriptions-item label="申请时间">{{ current?.applyTime }}</el-descriptions-item>
        <el-descriptions-item label="归档时间">{{ dash(current?.archiveTime) }}</el-descriptions-item>
        <el-descriptions-item label="申请原因" :span="2">{{ current?.reason }}</el-descriptions-item>
        <el-descriptions-item label="辅导员审核" :span="2">
          {{ dash(current?.teacherAuditor) }} · {{ dash(current?.teacherOpinion) }} · {{ dash(current?.teacherAuditTime) }}
        </el-descriptions-item>
        <el-descriptions-item label="院系教务终审" :span="2">
          {{ dash(current?.auditBy) }} · {{ dash(current?.auditOpinion) }} · {{ dash(current?.auditTime) }}
        </el-descriptions-item>
      </el-descriptions>
      <div style="margin-top: 14px">
        <b>证明材料</b>
        <el-empty v-if="!attachments.length" description="该申请没有上传附件" :image-size="40" />
        <div v-for="a in attachments" :key="a.id" style="display: flex; align-items: center; gap: 10px; padding: 4px 0">
          <span>{{ a.fileName }}</span>
          <span class="tiny">{{ (a.fileSize / 1024).toFixed(0) }} KB · {{ a.uploadedBy }} · {{ a.uploadedAt }}</span>
          <el-button link type="primary" @click="downloadAttach(a)">下载</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { attachmentApi, changeApi, metaApi } from '../api'
import { saveBlobResponse } from '../utils/download'
import { useUserStore } from '../stores/user'
import { changeStatusText, dash } from '../utils/format'

const store = useUserStore()
const meta = reactive({ changeTypes: [] })
const rows = ref([])
const loading = ref(false)
const saving = ref(false)
const query = reactive({ status: null, changeType: null, keyword: '' })
const page = reactive({ current: 1, size: 10, total: 0 })

const statusOptions = {
  PENDING_TEACHER: '待辅导员审核',
  PENDING_AFFAIRS: '待院系教务终审',
  APPROVED: '已通过',
  REJECTED: '已驳回',
  ARCHIVED: '已归档'
}
const TYPE = { DRAFT: 'info', PENDING_TEACHER: 'warning', PENDING_AFFAIRS: 'warning', APPROVED: 'success', REJECTED: 'danger', ARCHIVED: 'primary' }
const statusText = changeStatusText
const statusType = (s) => TYPE[s] || 'info'

const auditVisible = ref(false)
const auditRole = ref('teacher')
const auditForm = reactive({ result: 'APPROVED', opinion: '' })
const viewVisible = ref(false)
const current = ref(null)
const attachments = ref([])

async function downloadAttach(a) {
  const res = await attachmentApi.download(a.id)
  saveBlobResponse(res, a.fileName)
}

async function load() {
  loading.value = true
  try {
    const res = await changeApi.page({
      page: page.current,
      size: page.size,
      status: query.status || undefined,
      changeType: query.changeType || undefined,
      keyword: query.keyword || undefined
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

async function openAudit(row, role) {
  current.value = await changeApi.detail(row.id)
  auditRole.value = role
  auditForm.result = 'APPROVED'
  auditForm.opinion = ''
  auditVisible.value = true
}

async function confirmAudit() {
  saving.value = true
  try {
    const body = { result: auditForm.result, opinion: auditForm.opinion, version: current.value.version }
    if (auditRole.value === 'teacher') {
      await changeApi.teacherAudit(current.value.id, body)
      ElMessage.success(auditForm.result === 'APPROVED' ? '已转院系教务终审' : '已驳回')
    } else {
      await changeApi.audit(current.value.id, body)
      ElMessage.success(auditForm.result === 'APPROVED' ? '已通过，学籍状态已同步' : '已驳回')
    }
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

function openView(row) {
  current.value = row
  attachments.value = []
  attachmentApi.list(row.id).then((list) => { attachments.value = list }).catch(() => {})
  viewVisible.value = true
}

onMounted(async () => {
  const m = await metaApi.load()
  meta.changeTypes = m.changeTypes
  load()
})
</script>
