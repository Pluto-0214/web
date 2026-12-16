<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-input v-model="query.keyword" placeholder="工号 / 姓名" clearable style="width: 180px" @keyup.enter="search" />
      <el-select v-model="query.type" placeholder="全部类型" clearable style="width: 170px" @change="search">
        <el-option label="任课老师" value="COURSE" />
        <el-option label="辅导员" value="COUNSELOR" />
      </el-select>
      <el-button type="primary" @click="search">查询</el-button>
      <div style="flex: 1"></div>
      <span class="tiny">工号按 142800001 起自动顺延，新增后即生成登录账号（初始密码 123456）</span>
      <el-button @click="importVisible = true">批量导入</el-button>
      <el-button type="warning" @click="openCreate">+ 新增教师</el-button>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column prop="teacherNo" label="工号" width="130" />
        <el-table-column prop="name" label="姓名" width="100" />
        <el-table-column prop="gender" label="性别" width="70" />
        <el-table-column prop="typeName" label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="row.type === 'COUNSELOR' ? 'success' : 'info'" effect="plain" round>{{ row.typeName }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="title" label="职称" width="90" />
        <el-table-column label="所教课程 / 所带班级">
          <template #default="{ row }">
            <span v-if="row.courses?.length">{{ row.courses.join('、') }}</span>
            <span v-else-if="row.classes?.length">{{ row.classes.join('、') }}</span>
            <span v-else class="tiny">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="phone" label="电话" width="140" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'" effect="light" round>
              {{ row.status === 1 ? '在职' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="340" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="toggle(row)">{{ row.status === 1 ? '停用' : '启用' }}</el-button>
            <el-button v-if="row.type === 'COUNSELOR'" link type="warning" @click="openClasses(row)">管理班级</el-button>
            <el-button link @click="reset(row)">重置密码</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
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

    <el-dialog v-model="classVisible" title="指定辅导员管理班级" width="580px">
      <p class="tiny" style="margin-bottom: 10px">
        指定辅导员「{{ classUser?.name }}（{{ classUser?.teacherNo }}）」管理哪些班级；一个班级只保留一位辅导员，保存后立即生效。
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

    <ImportDialog v-model="importVisible" type="teachers" @done="search" />

    <el-dialog v-model="createVisible" title="新增教师" width="520px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="姓名">
          <el-input v-model="form.name" placeholder="请输入姓名" />
        </el-form-item>
        <el-form-item label="类型">
          <el-radio-group v-model="form.type">
            <el-radio-button label="COURSE">任课老师</el-radio-button>
            <el-radio-button label="COUNSELOR">辅导员</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="性别">
          <el-radio-group v-model="form.gender">
            <el-radio-button label="男" />
            <el-radio-button label="女" />
          </el-radio-group>
        </el-form-item>
        <el-form-item label="职称">
          <el-input v-model="form.title" placeholder="讲师 / 副教授 / 教授" />
        </el-form-item>
        <el-form-item label="所属院系">
          <el-select v-model="form.deptId" style="width: 100%" clearable placeholder="可留空">
            <el-option v-for="d in depts" :key="d.id" :label="d.label" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="电话">
          <el-input v-model="form.phone" placeholder="可留空" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { metaApi, teacherApi } from '../api'
import ImportDialog from '../components/ImportDialog.vue'

const rows = ref([])
const depts = ref([])
const loading = ref(false)
const saving = ref(false)
const createVisible = ref(false)
const importVisible = ref(false)
const query = reactive({ keyword: '', type: null })
const page = reactive({ current: 1, size: 10, total: 0 })
const form = reactive({ name: '', type: 'COURSE', gender: '男', title: '讲师', deptId: null, phone: '' })
const classVisible = ref(false)
const classUser = ref(null)
const allClasses = ref([])
const classChecked = ref([])

async function openClasses(row) {
  classUser.value = row
  allClasses.value = []
  classChecked.value = []
  classVisible.value = true
  const list = await teacherApi.classes(row.id)
  allClasses.value = list
  classChecked.value = list.filter((c) => c.managed).map((c) => c.id)
}

async function saveClasses() {
  saving.value = true
  try {
    await teacherApi.saveClasses(classUser.value.id, classChecked.value)
    ElMessage.success('管理班级已更新')
    classVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function load() {
  loading.value = true
  try {
    const res = await teacherApi.page({
      page: page.current,
      size: page.size,
      keyword: query.keyword || undefined,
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

function openCreate() {
  Object.assign(form, { name: '', type: 'COURSE', gender: '男', title: '讲师', deptId: null, phone: '' })
  createVisible.value = true
}

async function save() {
  if (!form.name.trim()) return ElMessage.warning('请输入姓名')
  saving.value = true
  try {
    const res = await teacherApi.create(form)
    ElMessage.success(`已新增：工号 ${res.teacherNo}，初始密码 123456`)
    createVisible.value = false
    search()
  } finally {
    saving.value = false
  }
}

async function toggle(row) {
  await teacherApi.toggle(row.id)
  ElMessage.success(row.status === 1 ? '已停用' : '已启用')
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(`确定删除教师「${row.name}（${row.teacherNo}）」及其登录账号吗？有任课、带班或审批记录的教师会被拒绝。`, '删除教师', { type: 'warning' })
  await teacherApi.remove(row.id)
  ElMessage.success('教师及其账号已删除')
  load()
}

async function reset(row) {
  await ElMessageBox.confirm(`确定把「${row.name}」的密码重置为 123456 吗？`, '重置密码', { type: 'warning' })
  await teacherApi.resetPassword(row.id)
  ElMessage.success('已重置为 123456，该教师下次登录需重新设置')
}

onMounted(async () => {
  const m = await metaApi.load()
  depts.value = m.depts
  load()
})
</script>
