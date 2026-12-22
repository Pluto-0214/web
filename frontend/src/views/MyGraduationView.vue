<template>
  <div>
    <div class="card panel">
      <div style="display: flex; align-items: center; margin-bottom: 10px">
        <h3 style="margin: 0">我的毕业预审结果</h3>
        <span class="tiny" style="margin-left: auto">系统预审后状态为「待审核」；院系教务人工审核后为「通过 / 未通过」；对系统预判未通过可提交申诉</span>
      </div>
      <el-empty v-if="!rows.length" description="院系教务尚未对你的专业年级进行毕业预审" />
      <el-table v-else :data="rows" stripe>
        <el-table-column prop="auditTime" label="预审时间" width="160" />
        <el-table-column prop="majorName" label="专业" width="180" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.auditMode === 'MANUAL' ? (row.result === 'PASS' ? 'success' : 'danger') : 'warning'" effect="light" round>
              {{ row.auditMode === 'MANUAL' ? (row.result === 'PASS' ? '通过' : '未通过') : '待审核' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="totalCredit" label="已修学分" width="110" />
        <el-table-column prop="gpa" label="GPA" width="90" />
        <el-table-column prop="failReason" label="未通过原因/系统预判" min-width="260" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.failReason">{{ row.failReason }}</span>
            <span v-else-if="row.auditMode !== 'MANUAL'" class="tiny">系统预判：通过</span>
            <span v-else class="tiny">—</span>
          </template>
        </el-table-column>
        <el-table-column label="审核人 / 说明" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <template v-if="row.auditMode === 'MANUAL'">
              <span>{{ row.auditor || '—' }}</span>
              <span v-if="row.auditNote" class="tiny">：{{ row.auditNote }}</span>
            </template>
            <span v-else class="tiny">待院系教务人工审核</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.result === 'FAIL'" link type="primary" @click="openAppeal(row)">申诉</el-button>
            <span v-else-if="row.auditMode !== 'MANUAL'" class="tiny">等待审核</span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <h3 style="margin: 0 0 10px">我的申诉记录</h3>
      <el-empty v-if="!appeals.length" description="还没有提交过申诉" />
      <el-table v-else :data="appeals" stripe>
        <el-table-column prop="createdAt" label="提交时间" width="160" />
        <el-table-column prop="reason" label="申诉理由" min-width="220" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === '待处理' ? 'warning' : (row.status === '已受理' ? 'success' : 'danger')" effect="light" round>
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="reply" label="院系教务回复" min-width="240" show-overflow-tooltip />
        <el-table-column prop="handledAt" label="处理时间" width="160" />
      </el-table>
    </div>

    <el-dialog v-model="visible" title="提交毕业预审申诉" width="520px">
      <p class="tiny" style="margin-bottom: 10px">系统预审判定：未通过。原因：{{ current?.failReason }}</p>
      <el-input v-model="reason" type="textarea" :rows="4" placeholder="请说明申诉理由，例如：已修课程未计入、成绩录入有误等（至少 5 个字）" />
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">提交申诉</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { graduationApi } from '../api'

const rows = ref([])
const appeals = ref([])
const visible = ref(false)
const current = ref(null)
const reason = ref('')
const saving = ref(false)

async function load() {
  rows.value = await graduationApi.my()
  appeals.value = await graduationApi.myAppeals()
}

function openAppeal(row) {
  current.value = row
  reason.value = ''
  visible.value = true
}

async function submit() {
  if ((reason.value || '').trim().length < 5) return ElMessage.warning('申诉理由至少 5 个字')
  saving.value = true
  try {
    await graduationApi.submitAppeal({ auditId: current.value.id, reason: reason.value })
    ElMessage.success('申诉已提交，等待院系教务回复')
    visible.value = false
    load()
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>
