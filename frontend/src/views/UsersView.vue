<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-input v-model="query.keyword" placeholder="账号 / 姓名" clearable style="width: 170px" @keyup.enter="search" />
      <el-select v-model="query.roleCode" placeholder="全部角色" clearable style="width: 140px" @change="search">
        <el-option v-for="r in roleOptions" :key="r" :label="roleName(r)" :value="r" />
      </el-select>
      <el-button type="primary" @click="search">查询</el-button>
      <el-button @click="reset">重置</el-button>
      <div style="flex: 1"></div>
      <span class="tiny">所属院系为空表示不限院系；设置后该账号只能看本院数据</span>
      <el-button @click="importVisible = true">批量导入</el-button>
      <el-button type="warning" @click="openCreate">+ 新增用户</el-button>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column prop="username" label="账号" width="150" />
        <el-table-column prop="realName" label="姓名" width="120" />
        <el-table-column label="角色" width="160">
          <template #default="{ row }">
            <el-select
              :model-value="row.roleCode"
              size="small"
              :disabled="row.username === 'admin'"
              @change="(v) => changeRole(row, v)"
            >
              <el-option v-for="r in roleOptions" :key="r" :label="roleName(r)" :value="r" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column label="所属院系" width="200">
          <template #default="{ row }">
            <el-select
              :model-value="row.deptId || 0"
              size="small"
              clearable
              @change="(v) => changeDept(row, v)"
            >
              <el-option label="不限院系" :value="0" />
              <el-option v-for="d in depts" :key="d.id" :label="d.label" :value="d.id" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column label="管理班级" min-width="170">
          <template #default="{ row }">
            <span v-if="row.roleCode === 'COUNSELOR'">{{ row.classNames || '未分配' }}</span>
            <span v-else class="tiny">—</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-switch
              :model-value="row.status === 1"
              :disabled="row.username === 'admin'"
              @change="(v) => toggleStatus(row, v)"
            />
          </template>
        </el-table-column>
        <el-table-column label="失败次数" width="90">
          <template #default="{ row }">{{ row.failCount }}</template>
        </el-table-column>
        <el-table-column label="锁定至" width="150">
          <template #default="{ row }">{{ row.lockUntil || '—' }}</template>
        </el-table-column>
        <el-table-column prop="createdAt" label="创建时间" width="150" />
        <el-table-column label="操作" width="290" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="resetPwd(row)">重置密码</el-button>
            <el-button v-if="row.roleCode === 'COUNSELOR'" link type="warning" @click="openClasses(row)">管理班级</el-button>
            <el-button v-if="row.lockUntil" link @click="unlock(row)">解锁</el-button>
            <el-button v-if="row.username !== 'admin'" link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="display: flex; justify-content: flex-end; margin-top: 14px">
        <el-pagination
          v-model:current-page="page.current"
          v-model:page-size="page.size"
          :total="page.total"
          layout="total, prev, pager, next"
          background
          @current-change="load"
        />
      </div>
    </div>

    <el-dialog v-model="createVisible" title="新增用户账号" width="480px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="账号">
          <el-input v-model="form.username" placeholder="登录账号，如 affairs_art" />
        </el-form-item>
        <el-form-item label="姓名">
          <el-input v-model="form.realName" placeholder="真实姓名" />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.roleCode" style="width: 100%">
            <el-option v-for="r in roleOptions" :key="r" :label="roleName(r)" :value="r" />
          </el-select>
        </el-form-item>
        <el-form-item label="所属院系">
          <el-select v-model="form.deptId" style="width: 100%" clearable placeholder="不限院系">
            <el-option v-for="d in depts" :key="d.id" :label="d.label" :value="d.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <p class="tiny">初始密码 123456，用户首次登录需修改密码。</p>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="classVisible" title="分配管理班级" width="580px">
      <p class="tiny" style="margin-bottom: 10px">
        为辅导员「{{ classUser?.realName }}（{{ classUser?.username }}）」分配管理班级；一个班级只能有一位辅导员，保存后立即生效。
      </p>
      <el-checkbox-group v-model="classChecked">
        <div v-for="c in allClasses" :key="c.id" style="margin-bottom: 6px">
          <el-checkbox :label="c.id">
            {{ c.className }}（{{ c.majorName }} · {{ c.grade }}级，{{ c.studentCount }} 人）
            <span v-if="c.managed" class="tiny">· 当前已管理</span>
          </el-checkbox>
        </div>
      </el-checkbox-group>
      <template #footer>
        <el-button @click="classVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveClasses">保存</el-button>
      </template>
    </el-dialog>

    <ImportDialog v-model="importVisible" type="users" @done="search" />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { metaApi, userApi } from '../api'
import ImportDialog from '../components/ImportDialog.vue'

const rows = ref([])
const depts = ref([])
const roleOptions = ref([])
const loading = ref(false)
const saving = ref(false)
const createVisible = ref(false)
const importVisible = ref(false)
const query = reactive({ keyword: '', roleCode: null })
const page = reactive({ current: 1, size: 10, total: 0 })
const form = reactive({ username: '', realName: '', roleCode: 'AFFAIRS', deptId: null })
const classVisible = ref(false)
const classUser = ref(null)
const allClasses = ref([])
const classChecked = ref([])

async function openClasses(row) {
  classUser.value = row
  allClasses.value = []
  classChecked.value = []
  classVisible.value = true
  const list = await userApi.classes(row.id)
  allClasses.value = list
  classChecked.value = list.filter((c) => c.managed).map((c) => c.id)
}

async function saveClasses() {
  saving.value = true
  try {
    await userApi.saveClasses(classUser.value.id, classChecked.value)
    ElMessage.success('管理班级已更新')
    classVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

function roleName(code) {
  return { ADMIN: '系统管理员', AFFAIRS: '教务管理员', TEACHER: '任课老师', COUNSELOR: '辅导员', STUDENT: '学生' }[code] || code
}

async function load() {
  loading.value = true
  try {
    const res = await userApi.page({
      page: page.current,
      size: page.size,
      keyword: query.keyword || undefined,
      roleCode: query.roleCode || undefined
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
  query.roleCode = null
  search()
}

async function changeRole(row, roleCode) {
  await userApi.update(row.id, { roleCode, status: row.status })
  ElMessage.success('角色已更新')
  load()
}

async function changeDept(row, deptId) {
  await userApi.update(row.id, { roleCode: row.roleCode, status: row.status, deptId: deptId || 0 })
  ElMessage.success(deptId ? '已限制为本院数据' : '已改为不限院系')
  load()
}

async function toggleStatus(row, enabled) {
  await userApi.update(row.id, { roleCode: row.roleCode, status: enabled ? 1 : 0 })
  ElMessage.success(enabled ? '账号已启用' : '账号已禁用')
  load()
}

async function resetPwd(row) {
  await ElMessageBox.confirm(`确定把「${row.username}」的密码重置为 123456 吗？`, '重置密码', { type: 'warning' })
  await userApi.resetPassword(row.id)
  ElMessage.success('已重置为 123456')
}

async function unlock(row) {
  await userApi.unlock(row.id)
  ElMessage.success('已解除锁定')
  load()
}

function openCreate() {
  Object.assign(form, { username: '', realName: '', roleCode: 'AFFAIRS', deptId: null })
  createVisible.value = true
}

async function save() {
  if (!form.username.trim() || !form.realName.trim()) return ElMessage.warning('请输入账号与姓名')
  saving.value = true
  try {
    await userApi.create({ ...form })
    ElMessage.success('已新增账号，初始密码 123456')
    createVisible.value = false
    search()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`确定删除账号「${row.username}」吗？`, '删除账号', { type: 'warning' })
  await userApi.remove(row.id)
  ElMessage.success('已删除')
  load()
}

onMounted(async () => {
  const m = await metaApi.load()
  depts.value = m.depts
  roleOptions.value = ['ADMIN', 'AFFAIRS', 'TEACHER', 'COUNSELOR', 'STUDENT']
  load()
})
</script>
