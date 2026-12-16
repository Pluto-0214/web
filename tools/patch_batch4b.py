# -*- coding: utf-8 -*-
"""第 4 批：用户批量导入 + 前端页面（用户管理增强、角色权限、审批环节配置）。"""
import io

BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu"
SRC = r"D:\JavaClass\Final_Project\frontend\src"
LOG = []


def read(rel, root):
    return io.open(root + "\\" + rel, encoding="utf-8").read()


def write(rel, s, root):
    io.open(root + "\\" + rel, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ==================== 后端：用户导入 ====================
s = read("service\\ImportService.java", BASE)
s = rep(s, """    private final ScoreService scoreService;

    public ImportService(StudentService studentService, StudentRepository studentRepository,
                         ClassInfoRepository classInfoRepository, TeacherService teacherService,
                         DepartmentRepository departmentRepository, CourseRepository courseRepository,
                         ScoreRepository scoreRepository, ScoreService scoreService) {""",
"""    private final ScoreService scoreService;
    private final UserService userService;

    public ImportService(StudentService studentService, StudentRepository studentRepository,
                         ClassInfoRepository classInfoRepository, TeacherService teacherService,
                         DepartmentRepository departmentRepository, CourseRepository courseRepository,
                         ScoreRepository scoreRepository, ScoreService scoreService,
                         UserService userService) {""", "ImportService 构造")
s = rep(s, """        this.scoreService = scoreService;
    }""",
"""        this.scoreService = scoreService;
        this.userService = userService;
    }""", "ImportService 赋值")
s = rep(s, """    /* ==================== 模板下载 ==================== */""",
"""    /* ==================== 用户账号导入 ==================== */

    public Dtos.ImportResult importUsers(MultipartFile file) throws IOException {
        Map<String, String> roles = Map.of(
                "系统管理员", "ADMIN", "教务管理员", "AFFAIRS", "任课老师", "TEACHER",
                "辅导员", "COUNSELOR", "学生", "STUDENT",
                "ADMIN", "ADMIN", "AFFAIRS", "AFFAIRS", "TEACHER", "TEACHER",
                "COUNSELOR", "COUNSELOR", "STUDENT", "STUDENT");
        Map<String, Long> deptIds = new HashMap<>();
        for (Department d : departmentRepository.findAllByOrderByIdAsc()) {
            deptIds.put(d.getDeptName(), d.getId());
        }
        List<String> errors = new ArrayList<>();
        int total = 0, success = 0;
        try (Workbook wb = WorkbookFactory.create(file.getInputStream())) {
            Sheet sheet = wb.getSheetAt(0);
            for (int i = 1; i <= sheet.getLastRowNum(); i++) {
                Row row = sheet.getRow(i);
                if (row == null || cell(row, 0).isEmpty()) {
                    continue;
                }
                total++;
                try {
                    String username = cell(row, 0);
                    String realName = cell(row, 1);
                    String roleText = cell(row, 2);
                    String deptName = cell(row, 3);
                    String role = roles.get(roleText);
                    if (role == null) {
                        throw new BusinessException("角色只能填 系统管理员/教务管理员/任课老师/辅导员/学生");
                    }
                    Long deptId = null;
                    if (StringUtils.hasText(deptName)) {
                        deptId = deptIds.get(deptName);
                        if (deptId == null) {
                            throw new BusinessException("院系不存在：" + deptName);
                        }
                    }
                    userService.create(new Dtos.UserCreate(username, realName, role, deptId));
                    success++;
                } catch (Exception e) {
                    errors.add("第 " + (i + 1) + " 行：" + rootMessage(e));
                }
            }
        }
        return result(total, success, errors);
    }

    /* ==================== 模板下载 ==================== */""", "ImportService 用户导入")
s = rep(s, """            case "scores" -> {
                headers = new String[]{"学号", "课程编号", "学期", "总评成绩", "考试类型（正考/补考/重修/缓考）"};
                sample = new String[]{"2023010101", "C001", "2025-2026-1", "86", "正考"};
            }""",
"""            case "scores" -> {
                headers = new String[]{"学号", "课程编号", "学期", "总评成绩", "考试类型（正考/补考/重修/缓考）"};
                sample = new String[]{"2023010101", "C001", "2025-2026-1", "86", "正考"};
            }
            case "users" -> {
                headers = new String[]{"账号", "姓名", "角色（系统管理员/教务管理员/任课老师/辅导员/学生）", "院系（可留空）"};
                sample = new String[]{"affairs_art", "艺术学院教务", "教务管理员", "数字媒体与创意设计学院"};
            }""", "ImportService 模板 users")
write("service\\ImportService.java", s, BASE)

s = read("web\\ImportController.java", BASE)
s = rep(s, """    @GetMapping("/template/{type}")""",
"""    @PostMapping("/users")
    @PreAuthorize("hasRole('ADMIN')")
    @Operation(summary = "批量导入用户账号", description = "初始密码 123456，首登需改密")
    public ApiResponse<Dtos.ImportResult> users(@RequestParam("file") MultipartFile file) throws IOException {
        return ApiResponse.ok("导入完成", importService.importUsers(file));
    }

    @GetMapping("/template/{type}")""", "ImportController users")
s = rep(s, """            case "scores" -> "成绩导入模板.xlsx";""",
"""            case "scores" -> "成绩导入模板.xlsx";
            case "users" -> "用户导入模板.xlsx";""", "ImportController 模板名")
write("web\\ImportController.java", s, BASE)

# ==================== 前端 ====================
s = read("api\\index.js", SRC)
s = rep(s, """  scores: (file) => upload('/import/scores', file),""",
"""  scores: (file) => upload('/import/scores', file),
  users: (file) => upload('/import/users', file),""", "api import users")
s += """
/** 角色与权限（RBAC 三表） */
export const roleApi = {
  roles: () => http.get('/roles'),
  permissions: () => http.get('/roles/permissions'),
  save: (roleCode, codes) => http.put(`/roles/${roleCode}/permissions`, { codes })
}

/** 审批流配置 */
export const approvalApi = {
  stages: () => http.get('/approval/stages'),
  save: (rows) => http.put('/approval/stages', rows)
}
"""
write("api\\index.js", s, SRC)

s = read("components\\ImportDialog.vue", SRC)
s = rep(s, """const titles = { students: '批量导入学生', teachers: '批量导入教师', scores: '批量导入成绩' }""",
"""const titles = { students: '批量导入学生', teachers: '批量导入教师', scores: '批量导入成绩', users: '批量导入用户账号' }""",
        "ImportDialog titles")
write("components\\ImportDialog.vue", s, SRC)

# ---- UsersView：重写（新增/删除/院系/批量导入） ----
write("views\\UsersView.vue", r'''<template>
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
        <el-table-column label="操作" width="210" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="resetPwd(row)">重置密码</el-button>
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
''', SRC)

# ---- 角色权限页 ----
write("views\\RolesView.vue", r'''<template>
  <div>
    <div class="card panel" style="margin-bottom: 14px">
      <span class="tiny">勾选即授权；保存后该角色的用户重新登录或刷新资料后生效（菜单与按钮会跟着变化）。</span>
    </div>
    <div v-for="r in roles" :key="r.roleCode" class="card panel" style="margin-bottom: 14px">
      <div style="display: flex; align-items: center; margin-bottom: 10px">
        <h3 style="margin: 0">{{ r.roleName }}（{{ r.roleCode }}）</h3>
        <span class="tiny" style="margin-left: 12px">{{ r.description }}</span>
        <el-button type="primary" size="small" style="margin-left: auto" :loading="savingCode === r.roleCode" @click="save(r)">
          保存
        </el-button>
      </div>
      <el-checkbox-group v-model="checked[r.roleCode]">
        <el-checkbox v-for="p in permissions" :key="p.code" :label="p.code" style="margin-right: 14px">
          {{ p.name }}<span class="tiny">（{{ p.module }}）</span>
        </el-checkbox>
      </el-checkbox-group>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { roleApi } from '../api'

const roles = ref([])
const permissions = ref([])
const checked = reactive({})
const savingCode = ref('')

async function load() {
  const [list, perms] = await Promise.all([roleApi.roles(), roleApi.permissions()])
  roles.value = list
  permissions.value = perms
  for (const r of list) checked[r.roleCode] = [...(r.permissions || [])]
}

async function save(role) {
  savingCode.value = role.roleCode
  try {
    await roleApi.save(role.roleCode, checked[role.roleCode] || [])
    ElMessage.success(`${role.roleName} 的权限已保存`)
  } finally {
    savingCode.value = ''
  }
}

onMounted(load)
</script>
''', SRC)

# ---- SettingsView：补审批环节配置 ----
s = read("views\\SettingsView.vue", SRC)
s = rep(s, """    </div>
  </div>
</template>""",
"""    </div>

    <div class="card panel" style="max-width: 900px; margin-top: 14px">
      <div style="display: flex; align-items: center; margin-bottom: 12px">
        <h3 style="margin: 0">异动审批环节</h3>
        <span class="tiny" style="margin-left: auto">可改环节名称与参与角色；停用「辅导员审核」则学生提交后直接进入教务处终审（终审环节不可停用）</span>
      </div>
      <el-table :data="stages" size="small">
        <el-table-column prop="seq" label="顺序" width="70" />
        <el-table-column label="环节名称" width="220">
          <template #default="{ row }">
            <el-input v-model="row.stageName" size="small" />
          </template>
        </el-table-column>
        <el-table-column label="参与角色（逗号分隔）" min-width="220">
          <template #default="{ row }">
            <el-input v-model="row.roleCodes" size="small" placeholder="如 COUNSELOR 或 ADMIN,AFFAIRS" />
          </template>
        </el-table-column>
        <el-table-column label="启用" width="90">
          <template #default="{ row }">
            <el-switch v-model="row.enabled" :active-value="1" :inactive-value="0" :disabled="row.stageCode === 'AFFAIRS'" />
          </template>
        </el-table-column>
      </el-table>
      <div style="margin-top: 12px">
        <el-button type="primary" :loading="stageSaving" @click="saveStages">保存审批环节</el-button>
      </div>
    </div>
  </div>
</template>""", "SettingsView 审批模板")
s = rep(s, """import { settingApi } from '../api'""",
"""import { approvalApi, settingApi } from '../api'""", "SettingsView import")
s = rep(s, """const items = ref([])
const loading = ref(false)
const saving = ref(false)""",
"""const items = ref([])
const stages = ref([])
const stageSaving = ref(false)
const loading = ref(false)
const saving = ref(false)

async function loadStages() {
  stages.value = await approvalApi.stages()
}

async function saveStages() {
  stageSaving.value = true
  try {
    await approvalApi.save(stages.value.map((s) => ({ ...s })))
    ElMessage.success('审批环节已保存')
  } finally {
    stageSaving.value = false
  }
}""", "SettingsView 审批脚本")
s = rep(s, """onMounted(load)""", """onMounted(() => {
  load()
  loadStages()
})""", "SettingsView 加载")
write("views\\SettingsView.vue", s, SRC)

# ---- api：userApi 补 create/remove ----
s = read("api\\index.js", SRC)
s = rep(s, """export const userApi = {
  page: (params) => http.get('/users/page', { params }),""",
"""export const userApi = {
  page: (params) => http.get('/users/page', { params }),
  create: (body) => http.post('/users', body),
  remove: (id) => http.delete(`/users/${id}`),""", "api userApi create/remove")
write("api\\index.js", s, SRC)

# ---- 路由 / 导航 / SPA ----
s = read("router\\index.js", SRC)
s = rep(s, """      { path: 'settings', name: 'settings',""",
"""      { path: 'roles', name: 'roles', component: () => import('../views/RolesView.vue'), meta: { title: '角色权限', sub: '角色-权限配置（RBAC 三表）', perm: 'role:manage' } },
      { path: 'settings', name: 'settings',""", "router roles")
write("router\\index.js", s, SRC)

s = read("layouts\\MainLayout.vue", SRC)
s = rep(s, "'logs', 'settings', 'notices', 'my-graduation', 'mine']",
        "'logs', 'roles', 'settings', 'notices', 'my-graduation', 'mine']", "nav roles")
write("layouts\\MainLayout.vue", s, SRC)

p = BASE + r"\web\SpaController.java"
s = io.open(p, encoding="utf-8").read()
if '"/roles"' not in s:
    s = s.replace('"/users", "/logs", "/settings", "/my-graduation",', '"/users", "/logs", "/roles", "/settings", "/my-graduation",')
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    LOG.append("ok: SpaController roles")

io.open(r"D:\JavaClass\Final_Project\tools\_patch_batch4b_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
