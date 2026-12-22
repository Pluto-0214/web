<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-select v-model="query.status" placeholder="全部状态" clearable style="width: 160px" @change="search">
        <el-option v-for="(v, k) in statusOptions" :key="k" :label="v" :value="k" />
      </el-select>
      <el-button type="primary" @click="search">筛选</el-button>
      <div style="flex: 1"></div>
      <span class="tiny">流程：提交 → 辅导员审核 → 院系教务终审 → 归档；草稿可修改，审核中可撤回后修改</span>
      <el-button type="warning" @click="openApply">+ 新建申请</el-button>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column label="单号" width="90">
          <template #default="{ row }">#{{ String(row.id).padStart(3, '0') }}</template>
        </el-table-column>
        <el-table-column prop="changeType" label="类型" width="100" />
        <el-table-column label="状态" width="150">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" effect="light" round>{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="applyTime" label="申请时间" width="160" />
        <el-table-column label="辅导员意见" width="150">
          <template #default="{ row }">{{ dash(row.teacherOpinion) }}</template>
        </el-table-column>
        <el-table-column label="院系教务意见" width="150">
          <template #default="{ row }">{{ dash(row.auditOpinion) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="320" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openView(row)">查看</el-button>
            <el-button v-if="['DRAFT', 'PENDING_TEACHER', 'PENDING_AFFAIRS'].includes(row.status)" link @click="startEdit(row)">修改</el-button>
            <el-button v-if="row.status === 'DRAFT'" link @click="submit(row)">提交</el-button>
            <el-button v-if="row.status === 'DRAFT'" link type="danger" @click="remove(row)">删除</el-button>
            <el-button v-if="['PENDING_TEACHER', 'PENDING_AFFAIRS'].includes(row.status)" link type="warning" @click="withdraw(row)">撤回</el-button>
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

    <el-dialog v-model="applyVisible" :title="editingId ? '修改异动申请' : '新建异动申请'" width="560px">
      <el-form :model="applyForm" label-width="90px">
        <el-form-item label="异动类型">
          <el-radio-group v-model="applyForm.changeType">
            <el-radio-button v-for="t in changeTypes" :key="t" :label="t">{{ t }}</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="申请原因">
          <el-input v-model="applyForm.reason" type="textarea" :rows="4" placeholder="至少 6 个字，说明具体情况" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="applyVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveApply">{{ editingId ? '保存修改' : '保存草稿' }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="viewVisible" title="申请详情" width="560px">
      <el-descriptions :column="2" border size="small">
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
        <div style="display: flex; align-items: center; margin-bottom: 8px">
          <b>证明材料</b>
          <span class="tiny" style="margin-left: 10px">pdf/jpg/png/doc/docx，单个不超过 5MB</span>
          <input v-if="current && current.status !== 'ARCHIVED'" type="file" style="margin-left: auto"
                 accept=".pdf,.jpg,.jpeg,.png,.doc,.docx" @change="uploadAttach" />
        </div>
        <el-empty v-if="!attachments.length" description="还没有上传附件" :image-size="40" />
        <div v-for="a in attachments" :key="a.id" style="display: flex; align-items: center; gap: 10px; padding: 4px 0">
          <span>{{ a.fileName }}</span>
          <span class="tiny">{{ (a.fileSize / 1024).toFixed(0) }} KB</span>
          <el-button link type="primary" @click="downloadAttach(a)">下载</el-button>
          <el-button v-if="current?.status === 'DRAFT'" link type="danger" @click="removeAttach(a)">删除</el-button>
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
import { changeStatusText, dash } from '../utils/format'

const rows = ref([])
const changeTypes = ref([])
const loading = ref(false)
const saving = ref(false)
const applyVisible = ref(false)
const viewVisible = ref(false)
const current = ref(null)
const attachments = ref([])

async function loadAttach(id) {
  attachments.value = await attachmentApi.list(id)
}

async function uploadAttach(e) {
  const file = e.target.files[0]
  if (!file) return
  await attachmentApi.upload(current.value.id, file)
  ElMessage.success('附件已上传')
  e.target.value = ''
  loadAttach(current.value.id)
}

async function removeAttach(a) {
  await ElMessageBox.confirm(`确定删除附件「${a.fileName}」吗？`, '删除附件', { type: 'warning' })
  await attachmentApi.remove(a.id)
  ElMessage.success('已删除')
  loadAttach(current.value.id)
}

async function downloadAttach(a) {
  const res = await attachmentApi.download(a.id)
  saveBlobResponse(res, a.fileName)
}
const query = reactive({ status: null })
const page = reactive({ current: 1, size: 10, total: 0 })
const applyForm = reactive({ changeType: '休学', reason: '' })
const editingId = ref(null)

const statusOptions = {
  DRAFT: '草稿',
  PENDING_TEACHER: '待辅导员审核',
  PENDING_AFFAIRS: '待院系教务终审',
  APPROVED: '已通过',
  REJECTED: '已驳回',
  ARCHIVED: '已归档'
}
const TYPE = { DRAFT: 'info', PENDING_TEACHER: 'warning', PENDING_AFFAIRS: 'warning', APPROVED: 'success', REJECTED: 'danger', ARCHIVED: 'primary' }
const statusText = changeStatusText
const statusType = (s) => TYPE[s] || 'info'

async function load() {
  loading.value = true
  try {
    const res = await changeApi.page({ page: page.current, size: page.size, status: query.status || undefined })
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

function openApply() {
  editingId.value = null
  Object.assign(applyForm, { changeType: changeTypes.value[0] || '休学', reason: '' })
  applyVisible.value = true
}

/** 修改申请：草稿直接改；审核中的先撤回为草稿再改（撤回会清空已有的审核结论） */
async function startEdit(row) {
  if (row.status !== 'DRAFT') {
    await ElMessageBox.confirm(
      `该申请当前为「${statusText(row.status)}」，修改需要先撤回为草稿、重新提交后重新走审批，是否继续？`,
      '修改申请',
      { type: 'warning' }
    )
    await changeApi.withdraw(row.id)
    ElMessage.success('已撤回为草稿，可以修改了')
  }
  editingId.value = row.id
  applyForm.changeType = row.changeType
  applyForm.reason = row.reason || ''
  applyVisible.value = true
}

async function saveApply() {
  if ((applyForm.reason || '').trim().length < 6) return ElMessage.warning('申请原因至少 6 个字')
  saving.value = true
  try {
    if (editingId.value) {
      await changeApi.update(editingId.value, { changeType: applyForm.changeType, reason: applyForm.reason })
      ElMessage.success('修改已保存')
    } else {
      await changeApi.apply(applyForm)
      ElMessage.success('已保存为草稿，记得点「提交」进入审批')
    }
    applyVisible.value = false
    editingId.value = null
    search()
  } finally {
    saving.value = false
  }
}

async function submit(row) {
  await changeApi.submit(row.id)
  ElMessage.success('已提交，等待辅导员审核')
  load()
}

async function withdraw(row) {
  await ElMessageBox.confirm('撤回后申请回到草稿，已产生的审核结论会清空，可修改后重新提交，确定吗？', '撤回申请', { type: 'warning' })
  await changeApi.withdraw(row.id)
  ElMessage.success('已撤回到草稿')
  load()
}

async function remove(row) {
  await ElMessageBox.confirm('删除后不可恢复，确定删除这条草稿吗？', '删除草稿', { type: 'warning' })
  await changeApi.remove(row.id)
  ElMessage.success('草稿已删除')
  load()
}

function openView(row) {
  current.value = row
  attachments.value = []
  loadAttach(row.id)
  viewVisible.value = true
}

onMounted(async () => {
  const m = await metaApi.load()
  changeTypes.value = m.changeTypes
  load()
})
</script>
