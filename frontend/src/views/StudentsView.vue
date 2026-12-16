<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-input v-model="query.keyword" placeholder="学号 / 姓名" clearable style="width: 180px" @keyup.enter="search" />
      <el-select v-model="query.classId" placeholder="全部班级" clearable style="width: 170px" @change="search">
        <el-option v-for="c in meta.classes" :key="c.id" :label="c.label" :value="c.id" />
      </el-select>
      <el-select v-model="query.status" placeholder="全部状态" clearable style="width: 140px" @change="search">
        <el-option v-for="s in ['在读', '休学', '转专业', '退学', '毕业']" :key="s" :label="s" :value="s" />
      </el-select>
      <el-button type="primary" @click="search">查询</el-button>
      <el-button @click="reset">重置</el-button>
      <div style="flex: 1"></div>
      <el-button v-if="store.has('student:edit')" @click="importVisible = true">批量导入</el-button>
      <el-button v-if="store.has('student:edit')" :loading="exporting" @click="exportExcel">导出 Excel</el-button>
      <el-button v-if="store.has('student:edit')" type="warning" @click="openCreate">+ 新增学籍</el-button>
      <div class="tiny" style="width: 100%">已有成绩/异动/审核/预警记录的学生不能删除，操作列只提供“归档”；只有刚录入的空档案才显示“删除”。</div>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column prop="studentNo" label="学号" width="120" />
        <el-table-column label="姓名" width="150">
          <template #default="{ row }">
            <div style="display: flex; align-items: center; gap: 8px">
              <el-avatar :size="28" style="background: linear-gradient(135deg, #7fb0ff, #2b6be8); font-size: 12px">
                {{ row.name.slice(0, 1) }}
              </el-avatar>
              <div>
                <div style="font-weight: 600">{{ row.name }}</div>
                <div class="tiny">{{ row.gender }} · {{ row.enrollYear }}级</div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="className" label="班级" width="130" />
        <el-table-column label="专业 / 院系" min-width="200">
          <template #default="{ row }">
            <div>{{ row.majorName }}</div>
            <div class="tiny">{{ row.deptName }}</div>
          </template>
        </el-table-column>
        <el-table-column label="学籍状态" width="110">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" effect="light" round>{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="联系电话" width="140">
          <template #default="{ row }">{{ dash(row.phone) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="210" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDetail(row.id)">详情</el-button>
            <el-button v-if="store.has('student:edit')" link @click="openEdit(row)">编辑</el-button>
            <el-button v-if="store.has('student:edit') && row.archived !== 1 && !row.deletable" link type="warning" @click="openArchive(row)">归档</el-button>
            <el-tooltip v-if="row.archived === 1" content="已归档，只读" placement="top">
              <el-tag type="info" size="small">已归档</el-tag>
            </el-tooltip>
            <el-button v-if="store.has('student:edit') && row.archived !== 1 && row.deletable" link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="display: flex; justify-content: flex-end; margin-top: 14px">
        <el-pagination
          v-model:current-page="page.current"
          v-model:page-size="page.size"
          :page-sizes="[10, 20, 50]"
          :total="page.total"
          layout="total, sizes, prev, pager, next"
          background
          @current-change="load"
          @size-change="load"
        />
      </div>
    </div>

    <!-- 详情 -->
    <el-dialog v-model="detailVisible" title="学籍详情" width="900px">
      <student-detail-panel :detail="detail" />
    </el-dialog>

    <!-- 新增 / 编辑 -->
    <ImportDialog v-model="importVisible" type="students" @done="load" />

    <el-dialog v-model="archiveVisible" title="办理归档" width="480px">
      <el-alert type="warning" :closable="false" title="归档后学籍为只读，不能再修改或删除" style="margin-bottom: 12px" />
      <el-form label-width="90px">
        <el-form-item label="归档类型">
          <el-radio-group v-model="archiveForm.archiveType">
            <el-radio-button label="毕业">毕业（需先通过毕业预审）</el-radio-button>
            <el-radio-button label="退学">退学</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="archiveForm.reason" type="textarea" :rows="2" placeholder="归档原因或备注（可留空）" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="archiveVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="confirmArchive">确认归档</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="formVisible" :title="form.id ? '编辑学籍' : '新增学籍'" width="680px">
      <el-form :model="form" label-width="90px">
        <el-row :gutter="14">
          <el-col :span="12"><el-form-item label="学号"><el-input v-model="form.studentNo" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="姓名"><el-input v-model="form.name" /></el-form-item></el-col>
          <el-col :span="12">
            <el-form-item label="性别">
              <el-select v-model="form.gender" style="width: 100%">
                <el-option label="男" value="男" />
                <el-option label="女" value="女" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="班级">
              <el-select v-model="form.classId" style="width: 100%">
                <el-option v-for="c in meta.classes" :key="c.id" :label="c.label" :value="c.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12"><el-form-item label="入学年份"><el-input-number v-model="form.enrollYear" :min="2000" :max="2100" style="width: 100%" /></el-form-item></el-col>
          <el-col :span="12">
            <el-form-item label="学籍状态">
              <el-select v-model="form.status" style="width: 100%">
                <el-option v-for="s in ['在读', '休学', '转专业', '退学', '毕业']" :key="s" :label="s" :value="s" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12"><el-form-item label="联系电话"><el-input v-model="form.phone" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="邮箱"><el-input v-model="form.email" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="身份证号"><el-input v-model="form.idCard" placeholder="18 位，可留空" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="家庭住址"><el-input v-model="form.address" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="监护人"><el-input v-model="form.guardianName" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="监护人电话"><el-input v-model="form.guardianPhone" /></el-form-item></el-col>
        </el-row>
        <el-form-item v-if="form.id" label="照片">
          <div style="display: flex; align-items: center; gap: 12px">
            <img v-if="form.photoUrl" :src="form.photoUrl" alt="照片" style="width: 72px; height: 96px; object-fit: cover; border-radius: 8px" />
            <span v-else class="tiny">未上传</span>
            <input type="file" accept="image/png,image/jpeg" @change="uploadPhoto" />
            <span class="tiny">jpg / png，≤2MB</span>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { exportApi, metaApi, studentApi } from '../api'
import ImportDialog from '../components/ImportDialog.vue'
import { useUserStore } from '../stores/user'
import { dash } from '../utils/format'
import { saveBlobResponse } from '../utils/download'
import StudentDetailPanel from '../components/StudentDetailPanel.vue'

const store = useUserStore()
const meta = reactive({ classes: [] })
const rows = ref([])
const loading = ref(false)
const query = reactive({ keyword: '', classId: null, status: null })
const page = reactive({ current: 1, size: 10, total: 0 })
const exporting = ref(false)
const importVisible = ref(false)

const STATUS_TYPE = { 在读: 'success', 休学: 'warning', 转专业: 'primary', 退学: 'danger', 毕业: 'info' }
const statusType = (s) => STATUS_TYPE[s] || 'info'

const detailVisible = ref(false)
const detail = ref(null)
const formVisible = ref(false)
const saving = ref(false)
const form = reactive({ id: null, studentNo: '', name: '', gender: '男', classId: null, enrollYear: 2024, status: '在读', phone: '', email: '', idCard: '', address: '', guardianName: '', guardianPhone: '', photoUrl: null })
const archiveVisible = ref(false)
const archiveForm = reactive({ archiveType: '毕业', reason: '', studentId: null })

async function load() {
  loading.value = true
  try {
    const res = await studentApi.page({
      page: page.current,
      size: page.size,
      keyword: query.keyword || undefined,
      classId: query.classId || undefined,
      status: query.status || undefined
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

function reset() {
  query.keyword = ''
  query.classId = null
  query.status = null
  search()
}

async function openDetail(id) {
  detail.value = await studentApi.detail(id)
  detailVisible.value = true
}

function openCreate() {
  Object.assign(form, { id: null, studentNo: '', name: '', gender: '男', classId: null, enrollYear: 2024, status: '在读', phone: '', email: '', idCard: '', address: '', guardianName: '', guardianPhone: '', photoUrl: null })
  formVisible.value = true
}

function openEdit(row) {
  Object.assign(form, {
    id: row.id,
    studentNo: row.studentNo,
    name: row.name,
    gender: row.gender,
    classId: row.classId,
    enrollYear: row.enrollYear,
    status: row.status,
    phone: row.phone,
    email: row.email,
    idCard: row.idCard || '',
    address: row.address || '',
    guardianName: row.guardianName || '',
    guardianPhone: row.guardianPhone || '',
    photoUrl: row.photoUrl || null
  })
  formVisible.value = true
}

async function save() {
  if (!form.studentNo || !form.name) {
    ElMessage.warning('学号和姓名不能为空')
    return
  }
  saving.value = true
  try {
    const payload = { ...form }
    delete payload.id
    delete payload.photoUrl
    if (form.id) await studentApi.update(form.id, payload)
    else await studentApi.create(payload)
    ElMessage.success(form.id ? '已保存修改' : '新增学籍成功')
    formVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function uploadPhoto(e) {
  const file = e.target.files[0]
  if (!file) return
  await studentApi.uploadPhoto(form.id, file)
  ElMessage.success('照片已上传')
  const d = await studentApi.detail(form.id)
  form.photoUrl = d.base.photoUrl
  e.target.value = ''
}

function openArchive(row) {
  archiveForm.studentId = row.id
  archiveForm.archiveType = row.status === '退学' ? '退学' : '毕业'
  archiveForm.reason = ''
  archiveVisible.value = true
}

async function confirmArchive() {
  saving.value = true
  try {
    await studentApi.archive(archiveForm.studentId, { archiveType: archiveForm.archiveType, reason: archiveForm.reason })
    ElMessage.success('已归档，学籍转为只读')
    archiveVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`确定删除学生「${row.name}」吗？有成绩或异动记录时会被拒绝。`, '删除确认', { type: 'warning' })
  await studentApi.remove(row.id)
  ElMessage.success('已删除')
  load()
}

async function exportExcel() {
  exporting.value = true
  try {
    const res = await exportApi.students({
      keyword: query.keyword || undefined,
      classId: query.classId || undefined,
      status: query.status || undefined
    })
    saveBlobResponse(res, '学籍名册.xlsx')
    ElMessage.success('已开始下载')
  } finally {
    exporting.value = false
  }
}

onMounted(async () => {
  meta.classes = (await metaApi.load()).classes
  load()
})
</script>
