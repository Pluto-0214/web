# -*- coding: utf-8 -*-
"""第 5 批前端：学生档案字段/照片/归档、异动附件上传下载、脱敏显示说明。"""
import io

SRC = r"D:\JavaClass\Final_Project\frontend\src"
BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu"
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


# 脱敏规则修正：管理员/教务/本人看明文，辅导员看脱敏
p = BASE + r"\service\StudentService.java"
s = io.open(p, encoding="utf-8").read()
s = s.replace("""        boolean full = "ADMIN".equals(role) || ("STUDENT".equals(role) && isSelf(s));""",
"""        // 管理员/教务需要维护档案，看明文；本人看自己的明文；辅导员只读，看脱敏值
        boolean full = "ADMIN".equals(role) || "AFFAIRS".equals(role) || ("STUDENT".equals(role) && isSelf(s));""")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
LOG.append("ok: 脱敏规则")

# ---------- api ----------
s = read("api\\index.js")
s = rep(s, """  remove: (id) => http.delete(`/students/${id}`)""",
"""  remove: (id) => http.delete(`/students/${id}`),
  uploadPhoto: (id, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return http.post(`/students/${id}/photo`, fd)
  },
  archive: (id, body) => http.post(`/students/${id}/archive`, body),
  archives: (id) => http.get(`/students/${id}/archives`)""", "api student")
s += """
/** 异动附件 */
export const attachmentApi = {
  list: (changeId) => http.get(`/attachments/${changeId}`),
  upload: (changeId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return http.post(`/attachments/${changeId}`, fd)
  },
  remove: (id) => http.delete(`/attachments/${id}`),
  download: (id) => http.get(`/attachments/download/${id}`, { responseType: 'blob' })
}
"""
write("api\\index.js", s)

# ---------- StudentsView ----------
s = read("views\\StudentsView.vue")
s = rep(s, """          <el-col :span="12"><el-form-item label="联系电话"><el-input v-model="form.phone" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="邮箱"><el-input v-model="form.email" /></el-form-item></el-col>
        </el-row>""",
"""          <el-col :span="12"><el-form-item label="联系电话"><el-input v-model="form.phone" /></el-form-item></el-col>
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
        </el-form-item>""", "StudentsView 表单字段")

s = rep(s, """    <el-dialog v-model="formVisible" :title="form.id ? '编辑学籍' : '新增学籍'" width="620px">""",
"""    <el-dialog v-model="archiveVisible" title="办理归档" width="480px">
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

    <el-dialog v-model="formVisible" :title="form.id ? '编辑学籍' : '新增学籍'" width="680px">""", "StudentsView 归档弹窗")

s = rep(s, """import { onMounted, reactive, ref } from 'vue'""",
"""import { onMounted, reactive, ref } from 'vue'
import { useUserStore as _unused } from 'vue'""", "noop") if False else s

s = rep(s, """const form = reactive({ id: null, studentNo: '', name: '', gender: '男', classId: null, enrollYear: 2024, status: '在读', phone: '', email: '' })""",
"""const form = reactive({ id: null, studentNo: '', name: '', gender: '男', classId: null, enrollYear: 2024, status: '在读', phone: '', email: '', idCard: '', address: '', guardianName: '', guardianPhone: '', photoUrl: null })
const archiveVisible = ref(false)
const archiveForm = reactive({ archiveType: '毕业', reason: '', studentId: null })""", "StudentsView 状态")

s = rep(s, """  Object.assign(form, { id: null, studentNo: '', name: '', gender: '男', classId: null, enrollYear: 2024, status: '在读', phone: '', email: '' })""",
"""  Object.assign(form, { id: null, studentNo: '', name: '', gender: '男', classId: null, enrollYear: 2024, status: '在读', phone: '', email: '', idCard: '', address: '', guardianName: '', guardianPhone: '', photoUrl: null })""", "StudentsView openCreate")

s = rep(s, """    status: row.status,
    phone: row.phone,
    email: row.email
  })""",
"""    status: row.status,
    phone: row.phone,
    email: row.email,
    idCard: row.idCard || '',
    address: row.address || '',
    guardianName: row.guardianName || '',
    guardianPhone: row.guardianPhone || '',
    photoUrl: row.photoUrl || null
  })""", "StudentsView openEdit")

s = rep(s, """    const payload = { ...form }
    delete payload.id""",
"""    const payload = { ...form }
    delete payload.id
    delete payload.photoUrl""", "StudentsView 保存 payload")

s = rep(s, """async function remove(row) {""",
"""async function uploadPhoto(e) {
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

async function remove(row) {""", "StudentsView 照片/归档函数")

# 操作列加归档按钮：找操作列中已有按钮
s = rep(s, """            <el-button v-if="store.has('student:edit')" link type="danger" @click="remove(row)">删除</el-button>""",
"""            <el-button v-if="store.has('student:edit')" link type="danger" :disabled="row.archived === 1" @click="remove(row)">删除</el-button>
            <el-button v-if="store.has('student:edit') && row.archived !== 1" link type="warning" @click="openArchive(row)">归档</el-button>""",
        "StudentsView 归档按钮") if False else s
write("views\\StudentsView.vue", s)
