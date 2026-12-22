# -*- coding: utf-8 -*-
"""第 3 批前端：成绩发布、预审公开与申诉、系统设置、多轮成绩展示。"""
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


# ---------- api ----------
s = read("api\\index.js")
s = rep(s, """  save: (scoreId, totalScore) => http.post(`/scores/${scoreId}`, { scoreId, totalScore }),""",
"""  save: (scoreId, totalScore) => http.post(`/scores/${scoreId}`, { scoreId, totalScore }),
  publish: (body) => http.post('/scores/publish', body),""", "api scores publish")
s = rep(s, """  page: (params) => http.get('/graduation/page', { params })""",
"""  page: (params) => http.get('/graduation/page', { params }),
  my: () => http.get('/graduation/my'),
  submitAppeal: (body) => http.post('/graduation/appeals', body),
  myAppeals: () => http.get('/graduation/appeals/my'),
  appealPage: (params) => http.get('/graduation/appeals/page', { params }),
  handleAppeal: (id, body) => http.post(`/graduation/appeals/${id}/handle`, body)""", "api graduation appeals")
s += """
/** 系统设置（预警阈值） */
export const settingApi = {
  all: () => http.get('/settings'),
  update: (values) => http.put('/settings', values)
}
"""
write("api\\index.js", s)

# ---------- ScoreEntryView：发布状态列 ----------
s = read("views\\ScoreEntryView.vue")
s = rep(s, """        <el-table-column label="操作" width="210">""",
"""        <el-table-column label="发布" width="100">
          <template #default="{ row }">
            <el-tag :type="row.published === 1 ? 'success' : 'info'" effect="plain" round>
              {{ row.published === 1 ? '已发布' : '未发布' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="210">""", "ScoreEntry 发布列")
write("views\\ScoreEntryView.vue", s)

# ---------- ScoreBoardView：重写（课程/学期筛选 + 发布） ----------
write("views\\ScoreBoardView.vue", r'''<template>
  <div>
    <div class="card panel" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center">
      <el-input v-model="query.keyword" placeholder="学号 / 姓名" clearable style="width: 160px" @keyup.enter="search" />
      <el-select v-model="query.classId" placeholder="全部班级" clearable style="width: 150px" @change="search">
        <el-option v-for="c in classes" :key="c.id" :label="c.label" :value="c.id" />
      </el-select>
      <el-select v-model="query.courseId" placeholder="全部课程" clearable filterable style="width: 170px" @change="search">
        <el-option v-for="c in courses" :key="c.id" :label="c.label" :value="c.id" />
      </el-select>
      <el-button type="primary" @click="search">查询</el-button>
      <el-button v-if="store.isAffairs()" type="warning" @click="importVisible = true">批量导入成绩</el-button>
      <div style="flex: 1"></div>
      <template v-if="store.isAffairs()">
        <el-select v-model="publishSemester" placeholder="发布学期" style="width: 150px">
          <el-option v-for="s in semesters" :key="s" :label="s" :value="s" />
        </el-select>
        <el-button type="success" :disabled="!query.courseId || !publishSemester" @click="publish(true)">发布所选课程</el-button>
        <el-button :disabled="!query.courseId || !publishSemester" @click="publish(false)">取消发布</el-button>
      </template>
      <span v-if="!store.isAffairs()" class="tiny">{{ store.roleCode === 'COUNSELOR' ? '只显示本班学生' : '可查看全部学生' }}</span>
    </div>

    <div class="card panel" style="margin-top: 14px">
      <el-table :data="rows" v-loading="loading" stripe>
        <el-table-column prop="studentNo" label="学号" width="140" />
        <el-table-column prop="studentName" label="姓名" width="110" />
        <el-table-column prop="className" label="班级" width="130" />
        <el-table-column prop="courseName" label="课程" />
        <el-table-column prop="semester" label="学期" width="140" />
        <el-table-column prop="totalScore" label="成绩" width="90" />
        <el-table-column prop="gradePoint" label="绩点" width="90" />
        <el-table-column label="结果" width="100">
          <template #default="{ row }">
            <el-tag :type="row.isPass === 1 ? 'success' : 'danger'" effect="light" round>
              {{ row.isPass === 1 ? '通过' : '未通过' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="发布" width="100">
          <template #default="{ row }">
            <el-tag :type="row.published === 1 ? 'success' : 'info'" effect="plain" round>
              {{ row.published === 1 ? '已发布' : '未发布' }}
            </el-tag>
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

    <ImportDialog v-model="importVisible" type="scores" @done="search" />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { metaApi, scoreApi } from '../api'
import ImportDialog from '../components/ImportDialog.vue'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const rows = ref([])
const classes = ref([])
const courses = ref([])
const semesters = ref([])
const loading = ref(false)
const importVisible = ref(false)
const publishSemester = ref('')
const query = reactive({ keyword: '', classId: null, courseId: null })
const page = reactive({ current: 1, size: 10, total: 0 })

async function load() {
  loading.value = true
  try {
    const res = await scoreApi.page({
      page: page.current,
      size: page.size,
      keyword: query.keyword || undefined,
      classId: query.classId || undefined,
      courseId: query.courseId || undefined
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

async function publish(flag) {
  const n = await scoreApi.publish({ courseId: query.courseId, semester: publishSemester.value, published: flag })
  ElMessage.success(flag ? `已发布 ${n} 条成绩，学生端现在可见` : `已取消发布 ${n} 条成绩`)
  load()
}

onMounted(async () => {
  const m = await metaApi.load()
  classes.value = m.classes
  courses.value = m.courses || []
  semesters.value = m.semesters || []
  publishSemester.value = semesters.value[0] || ''
  load()
})
</script>
''')

# ---------- GraduationView：申诉区域 ----------
s = read("views\\GraduationView.vue")
s = rep(s, """    </div>
  </div>
</template>

<script setup>""",
"""    </div>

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

<script setup>""", "GraduationView 申诉模板")

s = rep(s, """const exporting = ref(false)""",
"""const exporting = ref(false)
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
}""", "GraduationView 申诉脚本")

s = rep(s, """  if (m.majors.length) form.majorId = m.majors[0].id
  load()
})""",
"""  if (m.majors.length) form.majorId = m.majors[0].id
  load()
  loadAppeals()
})""", "GraduationView 申诉加载")
write("views\\GraduationView.vue", s)

# ---------- 我的毕业预审（学生） ----------
write("views\\MyGraduationView.vue", r'''<template>
  <div>
    <div class="card panel">
      <div style="display: flex; align-items: center; margin-bottom: 10px">
        <h3 style="margin: 0">我的毕业预审结果</h3>
        <span class="tiny" style="margin-left: auto">由院系教务按培养方案批量预审生成；对结论有异议可以提交申诉</span>
      </div>
      <el-empty v-if="!rows.length" description="院系教务尚未对你的专业年级进行毕业预审" />
      <el-table v-else :data="rows" stripe>
        <el-table-column prop="auditTime" label="预审时间" width="160" />
        <el-table-column prop="majorName" label="专业" width="180" />
        <el-table-column label="结论" width="100">
          <template #default="{ row }">
            <el-tag :type="row.result === 'PASS' ? 'success' : 'danger'" effect="light" round>
              {{ row.result === 'PASS' ? '通过' : '未通过' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="totalCredit" label="已修学分" width="110" />
        <el-table-column prop="gpa" label="GPA" width="90" />
        <el-table-column prop="failReason" label="未通过原因" min-width="300" show-overflow-tooltip />
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.result === 'FAIL'" link type="primary" @click="openAppeal(row)">申诉</el-button>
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
      <p class="tiny" style="margin-bottom: 10px">预审结论：未通过。未通过原因：{{ current?.failReason }}</p>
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
''')

# ---------- 系统设置（管理员） ----------
write("views\\SettingsView.vue", r'''<template>
  <div>
    <div class="card panel" style="max-width: 720px">
      <div style="display: flex; align-items: center; margin-bottom: 12px">
        <h3 style="margin: 0">规则阈值</h3>
        <span class="tiny" style="margin-left: auto">保存后重新生成预警即按新阈值计算</span>
      </div>
      <el-form v-loading="loading" label-width="220px">
        <el-form-item v-for="s in items" :key="s.key" :label="s.description || s.key">
          <el-input v-model="s.value" style="width: 160px" />
          <span class="tiny" style="margin-left: 10px">{{ s.key }}</span>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="save">保存</el-button>
          <el-button @click="load">重置</el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { settingApi } from '../api'

const items = ref([])
const loading = ref(false)
const saving = ref(false)

async function load() {
  loading.value = true
  try {
    items.value = await settingApi.all()
  } finally {
    loading.value = false
  }
}

async function save() {
  saving.value = true
  try {
    const map = {}
    for (const s of items.value) map[s.key] = s.value
    await settingApi.update(map)
    ElMessage.success('配置已保存')
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>
''')

# ---------- 路由 / 导航 / SPA ----------
s = read("router\\index.js")
s = rep(s, """      { path: 'logs', name: 'logs',""",
"""      { path: 'my-graduation', name: 'my-graduation', component: () => import('../views/MyGraduationView.vue'), meta: { title: '我的毕业预审', sub: '查看毕业预审结果并提交申诉', perm: 'student:self' } },
      { path: 'settings', name: 'settings', component: () => import('../views/SettingsView.vue'), meta: { title: '系统设置', sub: '预警规则阈值', perm: 'setting:manage' } },
      { path: 'logs', name: 'logs',""", "router batch3")
write("router\\index.js", s)

s = read("layouts\\MainLayout.vue")
s = rep(s, "'scores', 'score-board', 'teachers', 'users', 'logs', 'notices', 'mine']",
        "'scores', 'score-board', 'teachers', 'users', 'logs', 'settings', 'notices', 'my-graduation', 'mine']",
        "nav batch3")
write("layouts\\MainLayout.vue", s)

p = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu\web\SpaController.java"
s = io.open(p, encoding="utf-8").read()
if '"/settings"' not in s:
    s = s.replace('"/teachers", "/users", "/logs",', '"/teachers", "/users", "/logs", "/settings", "/my-graduation",')
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    LOG.append("ok: SpaController")

io.open(r"D:\JavaClass\Final_Project\tools\_patch_batch3_fe_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
