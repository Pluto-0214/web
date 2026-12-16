# -*- coding: utf-8 -*-
"""第 1 批前端改动：日志页、成绩增删与留痕、预警处理备注、异动撤回删除、改密提示。"""
import io

SRC = r"D:\JavaClass\Final_Project\frontend\src"
LOG = []


def read(rel):
    return io.open(SRC + "\\" + rel, encoding="utf-8").read()


def write(rel, s):
    io.open(SRC + "\\" + rel, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ---------- 1. api ----------
s = read("api\\index.js")
s = rep(s, """  teacherAudit: (id, body) => http.post(`/status-changes/${id}/teacher-audit`, body),""",
"""  withdraw: (id) => http.post(`/status-changes/${id}/withdraw`),
  remove: (id) => http.delete(`/status-changes/${id}`),
  teacherAudit: (id, body) => http.post(`/status-changes/${id}/teacher-audit`, body),""", "api changeApi")
s = rep(s, """  handle: (id) => http.post(`/warnings/${id}/handle`)""",
"""  handle: (id, note) => http.post(`/warnings/${id}/handle`, null, { params: { note } })""", "api warningApi")
s = rep(s, """  save: (scoreId, totalScore) => http.post(`/scores/${scoreId}`, { scoreId, totalScore }),""",
"""  save: (scoreId, totalScore) => http.post(`/scores/${scoreId}`, { scoreId, totalScore }),
  create: (body) => http.post('/scores', body),
  remove: (scoreId) => http.delete(`/scores/${scoreId}`),
  logs: (scoreId) => http.get(`/scores/${scoreId}/logs`),""", "api scoreApi")
s += """
/** 操作日志（管理员/教务） */
export const logApi = {
  page: (params) => http.get('/logs/page', { params })
}
"""
write("api\\index.js", s)

# ---------- 2. WarningsView：处理弹窗 + 处理人列 ----------
s = read("views\\WarningsView.vue")
s = rep(s, """        <el-table-column prop="createdAt" label="生成时间" width="160" />
        <el-table-column label="操作" width="110" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === '未处理' && store.isAffairs()" link type="primary" @click="handle(row)">
              标记处理
            </el-button>
          </template>
        </el-table-column>""",
"""        <el-table-column prop="createdAt" label="生成时间" width="160" />
        <el-table-column label="处理人" width="110">
          <template #default="{ row }">{{ row.handledBy || '—' }}</template>
        </el-table-column>
        <el-table-column label="处理时间" width="160">
          <template #default="{ row }">{{ row.handledAt || '—' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === '未处理' && store.isAffairs()" link type="primary" @click="openHandle(row)">
              标记处理
            </el-button>
            <el-tooltip v-else-if="row.handleNote" :content="row.handleNote" placement="top">
              <span class="tiny">处理说明</span>
            </el-tooltip>
          </template>
        </el-table-column>""", "WarningsView 列")
s = rep(s, """    </div>
  </div>
</template>""",
"""    </div>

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
</template>""", "WarningsView 弹窗")
s = rep(s, """const running = ref(false)""",
"""const running = ref(false)
const saving = ref(false)
const handleVisible = ref(false)
const handleNote = ref('')
const current = ref(null)""", "WarningsView state")
s = rep(s, """async function handle(row) {
  await warningApi.handle(row.id)
  ElMessage.success('已标记为处理')
  load()
}""",
"""function openHandle(row) {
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
}""", "WarningsView handle")
write("views\\WarningsView.vue", s)

# ---------- 3. MyChangesView：撤回 / 删除草稿 ----------
s = read("views\\MyChangesView.vue")
s = rep(s, """            <el-button link type="primary" @click="openView(row)">查看</el-button>
            <el-button v-if="row.status === 'DRAFT'" link @click="submit(row)">提交</el-button>""",
"""            <el-button link type="primary" @click="openView(row)">查看</el-button>
            <el-button v-if="row.status === 'DRAFT'" link @click="submit(row)">提交</el-button>
            <el-button v-if="row.status === 'DRAFT'" link type="danger" @click="remove(row)">删除</el-button>
            <el-button v-if="row.status === 'PENDING_TEACHER'" link type="warning" @click="withdraw(row)">撤回</el-button>""",
        "MyChangesView 按钮")
s = rep(s, """        <el-table-column label="操作" width="170" fixed="right">""",
"""        <el-table-column label="操作" width="230" fixed="right">""", "MyChangesView 列宽")
s = rep(s, """import { ElMessage } from 'element-plus'""",
"""import { ElMessage, ElMessageBox } from 'element-plus'""", "MyChangesView import")
s = rep(s, """function openView(row) {""",
"""async function withdraw(row) {
  await ElMessageBox.confirm('撤回后申请回到草稿，可修改后重新提交，确定吗？', '撤回申请', { type: 'warning' })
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

function openView(row) {""", "MyChangesView 函数")
write("views\\MyChangesView.vue", s)

# ---------- 4. ChangePasswordView：提示新规则 ----------
s = read("views\\ChangePasswordView.vue")
s = rep(s, """        <el-form-item label="新密码（至少 6 位）">""",
"""        <el-form-item label="新密码（至少 8 位，含字母和数字）">""", "改密页提示")
s = rep(s, """  if (form.newPassword.length < 6) return ElMessage.warning('新密码至少 6 位')""",
"""  if (form.newPassword.length < 8) return ElMessage.warning('新密码至少 8 位')
  if (!/[A-Za-z]/.test(form.newPassword) || !/[0-9]/.test(form.newPassword)) {
    return ElMessage.warning('新密码必须同时包含字母和数字')
  }""", "改密页校验")
write("views\\ChangePasswordView.vue", s)

# ---------- 5. ScoreEntryView 重写：新增 / 删除 / 修改记录 ----------
write("views\\ScoreEntryView.vue", r'''<template>
  <div>
    <div class="card panel" style="display: flex; gap: 12px; align-items: center; flex-wrap: wrap">
      <span>选择课程</span>
      <el-select v-model="courseId" style="width: 240px" placeholder="我所教的课程" @change="load">
        <el-option v-for="c in courses" :key="c.id" :label="c.label" :value="c.id" />
      </el-select>
      <el-button type="warning" @click="openCreate">+ 新增成绩</el-button>
      <span class="tiny">只显示学号与分数，不含姓名、班级与联系方式（隐私要求）；每次改分都会留痕</span>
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
        <el-table-column label="操作" width="210">
          <template #default="{ row }">
            <el-button link type="primary" @click="save(row)">保存</el-button>
            <el-button link @click="openLogs(row)">修改记录</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="createVisible" title="新增成绩" width="520px">
      <el-form :model="createForm" label-width="80px">
        <el-form-item label="课程">
          <el-select v-model="createForm.courseId" style="width: 100%">
            <el-option v-for="c in courses" :key="c.id" :label="c.label" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="学号">
          <el-input v-model="createForm.studentNo" placeholder="如 2023010101" />
        </el-form-item>
        <el-form-item label="学期">
          <el-input v-model="createForm.semester" placeholder="如 2025-2026-1" />
        </el-form-item>
        <el-form-item label="总评成绩">
          <el-input-number v-model="createForm.totalScore" :min="0" :max="100" :precision="1" />
        </el-form-item>
        <el-form-item label="考试类型">
          <el-radio-group v-model="createForm.examType">
            <el-radio-button label="正考" />
            <el-radio-button label="补考" />
            <el-radio-button label="重修" />
            <el-radio-button label="缓考" />
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveCreate">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="logVisible" title="成绩修改记录" width="640px">
      <el-empty v-if="!logs.length" description="这条成绩还没有修改记录" />
      <el-table v-else :data="logs" size="small">
        <el-table-column prop="createdAt" label="时间" width="150" />
        <el-table-column prop="operator" label="操作人" width="100" />
        <el-table-column label="动作" width="80">
          <template #default="{ row }">{{ actionText(row.action) }}</template>
        </el-table-column>
        <el-table-column label="旧值" width="80">
          <template #default="{ row }">{{ row.oldScore == null ? '—' : row.oldScore }}</template>
        </el-table-column>
        <el-table-column prop="newScore" label="新值" width="80" />
        <el-table-column prop="semester" label="学期" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { scoreApi } from '../api'

const courses = ref([])
const courseId = ref(null)
const rows = ref([])
const loading = ref(false)
const saving = ref(false)
const createVisible = ref(false)
const createForm = reactive({ courseId: null, studentNo: '', semester: '', totalScore: 60, examType: '正考' })
const logVisible = ref(false)
const logs = ref([])

const actionText = (a) => ({ UPDATE: '修改', CREATE: '新增', DELETE: '删除' }[a] || a)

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

function openCreate() {
  Object.assign(createForm, { courseId: courseId.value, studentNo: '', semester: '', totalScore: 60, examType: '正考' })
  createVisible.value = true
}

async function saveCreate() {
  if (!createForm.studentNo.trim()) return ElMessage.warning('请填写学号')
  saving.value = true
  try {
    await scoreApi.create({ ...createForm })
    ElMessage.success('已新增成绩')
    createVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`确定删除学号 ${row.studentNo} 的这条成绩吗？`, '删除成绩', { type: 'warning' })
  await scoreApi.remove(row.scoreId)
  ElMessage.success('已删除')
  load()
}

async function openLogs(row) {
  logs.value = await scoreApi.logs(row.scoreId)
  logVisible.value = true
}

onMounted(async () => {
  courses.value = await scoreApi.courses()
  if (courses.value.length) {
    courseId.value = courses.value[0].id
    load()
  }
})
</script>
''')

# ---------- 6. 操作日志页 ----------
write("views\\LogsView.vue", r'''<template>
  <div>
    <div class="card panel" style="display: flex; gap: 10px; flex-wrap: wrap; align-items: center">
      <el-input v-model="query.username" placeholder="账号" clearable style="width: 150px" @keyup.enter="search" />
      <el-input v-model="query.action" placeholder="动作，如 修改学籍" clearable style="width: 180px" @keyup.enter="search" />
      <el-date-picker v-model="range" type="daterange" value-format="YYYY-MM-DD" start-placeholder="开始日期" end-placeholder="结束日期" style="width: 260px" />
      <el-button type="primary" @click="search">查询</el-button>
      <el-button @click="reset">重置</el-button>
      <div style="flex: 1"></div>
      <span class="tiny">登录与所有新增/修改/删除/审批/导出操作都会记录</span>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column prop="createdAt" label="时间" width="170" />
        <el-table-column prop="username" label="账号" width="130" />
        <el-table-column prop="action" label="动作" width="150" />
        <el-table-column prop="detail" label="参数" min-width="340" show-overflow-tooltip />
        <el-table-column prop="ip" label="IP" width="140" />
      </el-table>

      <div style="display: flex; justify-content: flex-end; margin-top: 14px">
        <el-pagination
          v-model:current-page="page.current"
          v-model:page-size="page.size"
          :total="page.total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          background
          @current-change="load"
          @size-change="search"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { logApi } from '../api'

const rows = ref([])
const loading = ref(false)
const range = ref(null)
const query = reactive({ username: '', action: '' })
const page = reactive({ current: 1, size: 20, total: 0 })

async function load() {
  loading.value = true
  try {
    const res = await logApi.page({
      page: page.current,
      size: page.size,
      username: query.username || undefined,
      action: query.action || undefined,
      from: range.value ? range.value[0] : undefined,
      to: range.value ? range.value[1] : undefined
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
  query.username = ''
  query.action = ''
  range.value = null
  search()
}

onMounted(load)
</script>
''')

# ---------- 7. 路由 / 导航 / SPA 转发 ----------
s = read("router\\index.js")
s = rep(s, """      { path: 'teachers', name: 'teachers',""",
"""      { path: 'logs', name: 'logs', component: () => import('../views/LogsView.vue'), meta: { title: '操作日志', sub: '登录与业务操作留痕', perm: 'log:view' } },
      { path: 'teachers', name: 'teachers',""", "router logs")
write("router\\index.js", s)

s = read("layouts\\MainLayout.vue")
s = rep(s, "'scores', 'score-board', 'teachers', 'users', 'notices', 'mine']",
        "'scores', 'score-board', 'teachers', 'users', 'logs', 'notices', 'mine']", "nav logs")
write("layouts\\MainLayout.vue", s)

p = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu\web\SpaController.java"
s = io.open(p, encoding="utf-8").read()
if '"/logs"' not in s:
    s = s.replace('"/teachers", "/users",', '"/teachers", "/users", "/logs",')
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    LOG.append("ok: SpaController logs")
else:
    LOG.append("!! SpaController 已有 logs")

io.open(r"D:\JavaClass\Final_Project\tools\_patch1f_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
