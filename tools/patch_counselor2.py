# -*- coding: utf-8 -*-
"""院系教务/管理员在「教师管理」指定辅导员管理班级（与用户管理的分配互为同一份数据）。"""
import io

BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu"
FRONT = r"D:\JavaClass\Final_Project\frontend\src"
LOG = []


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ---------- TeacherService ----------
p = BASE + r"\service\TeacherService.java"
s = rd(p)
s = rep(s, """    private final com.yunorange.edu.repository.NotificationRepository notificationRepository;""",
"""    private final com.yunorange.edu.repository.NotificationRepository notificationRepository;
    private final com.yunorange.edu.repository.StudentRepository studentRepository;""", "TeacherService 字段")
s = rep(s, """                          com.yunorange.edu.repository.NotificationRepository notificationRepository,
                          com.yunorange.edu.repository.StudentStatusChangeRepository changeRepository) {""",
"""                          com.yunorange.edu.repository.NotificationRepository notificationRepository,
                          com.yunorange.edu.repository.StudentStatusChangeRepository changeRepository,
                          com.yunorange.edu.repository.StudentRepository studentRepository) {""", "TeacherService 构造")
s = rep(s, """        this.changeRepository = changeRepository;
    }""",
"""        this.changeRepository = changeRepository;
        this.studentRepository = studentRepository;
    }""", "TeacherService 赋值")
s = rep(s, """    private Dtos.TeacherRow toRow(Teacher t, Map<Long, String> courseNames,""",
"""    /* ==================== 辅导员管理班级（院系教务/管理员在教师管理中指定） ==================== */

    /** 全部班级 + 该辅导员是否管理（指定班级用） */
    @Transactional(readOnly = true)
    public List<Dtos.CounselorClassRow> counselorClasses(Long teacherId) {
        Teacher t = get(teacherId);
        if (!"COUNSELOR".equals(t.getType())) {
            throw new BusinessException(409, "只有辅导员才能查看管理班级");
        }
        List<Long> managed = classAdvisorRepository.findByTeacherId(teacherId).stream()
                .map(com.yunorange.edu.domain.ClassAdvisor::getClassId).toList();
        java.util.Map<Long, Long> counts = new java.util.HashMap<>();
        for (com.yunorange.edu.domain.Student st : studentRepository.findAll()) {
            if (st.getClassInfo() != null) {
                counts.merge(st.getClassInfo().getId(), 1L, Long::sum);
            }
        }
        return classInfoRepository.findAllWithMajor().stream().map(c -> new Dtos.CounselorClassRow(
                c.getId(), c.getClassName(), c.getMajor().getMajorName(), c.getMajor().getDept().getDeptName(),
                c.getGrade(), counts.getOrDefault(c.getId(), 0L).intValue(), managed.contains(c.getId()))).toList();
    }

    /** 指定辅导员管理哪些班级：一个班级只保留一位辅导员，未勾选的班级解除该辅导员的管理 */
    @Transactional
    public void assignClasses(Long teacherId, Dtos.ClassAssignRequest req) {
        Teacher t = get(teacherId);
        if (!"COUNSELOR".equals(t.getType())) {
            throw new BusinessException(409, "只有辅导员才能分配管理班级；任课老师不需要带班");
        }
        com.yunorange.edu.domain.SysUser account = userRepository.findByTeacherId(teacherId).orElse(null);
        if (account != null && !"COUNSELOR".equals(account.getRoleCode())) {
            throw new BusinessException(409, "该教师的登录账号当前角色不是「辅导员」，请先在用户管理里把角色改为辅导员");
        }
        List<Long> keep = req == null || req.classIds() == null ? List.of()
                : req.classIds().stream().filter(java.util.Objects::nonNull).distinct().toList();
        for (com.yunorange.edu.domain.ClassAdvisor ca : classAdvisorRepository.findByTeacherId(teacherId)) {
            if (!keep.contains(ca.getClassId())) {
                classAdvisorRepository.delete(ca);
            }
        }
        classAdvisorRepository.flush();
        for (Long classId : keep) {
            com.yunorange.edu.domain.ClassInfo ci = classInfoRepository.findById(classId)
                    .orElseThrow(() -> new BusinessException(404, "班级不存在：" + classId));
            com.yunorange.edu.domain.ClassAdvisor existing = classAdvisorRepository.findByClassId(ci.getId()).orElse(null);
            if (existing == null) {
                com.yunorange.edu.domain.ClassAdvisor ca = new com.yunorange.edu.domain.ClassAdvisor();
                ca.setClassId(ci.getId());
                ca.setTeacherId(teacherId);
                classAdvisorRepository.save(ca);
            } else if (!teacherId.equals(existing.getTeacherId())) {
                existing.setTeacherId(teacherId);
                classAdvisorRepository.save(existing);
            }
        }
        classAdvisorRepository.flush();
    }

    private Dtos.TeacherRow toRow(Teacher t, Map<Long, String> courseNames,""", "TeacherService 管理班级方法")
wr(p, s)

# ---------- TeacherController ----------
p = BASE + r"\web\TeacherController.java"
s = rd(p)
s = rep(s, """    @PostMapping("/{id}/reset-password")""",
"""    @GetMapping("/{id}/classes")
    @PreAuthorize("hasAuthority('teacher:manage')")
    @Operation(summary = "辅导员管理班级：全部班级与勾选状态")
    public ApiResponse<java.util.List<Dtos.CounselorClassRow>> classes(@PathVariable Long id) {
        return ApiResponse.ok(teacherService.counselorClasses(id));
    }

    @PutMapping("/{id}/classes")
    @PreAuthorize("hasAuthority('teacher:manage')")
    @Operation(summary = "指定辅导员管理班级", description = "一个班级只保留一位辅导员；未勾选的班级解除该辅导员的管理")
    public ApiResponse<Void> assignClasses(@PathVariable Long id, @RequestBody Dtos.ClassAssignRequest req) {
        teacherService.assignClasses(id, req);
        return ApiResponse.ok("管理班级已更新", null);
    }

    @PostMapping("/{id}/reset-password")""", "TeacherController 管理班级接口")
wr(p, s)

# ---------- OpLog ----------
p = BASE + r"\common\OpLogAspect.java"
s = rd(p)
s = rep(s, """            Map.entry("UserController.assignClasses", "分配辅导员管理班级"),""",
"""            Map.entry("UserController.assignClasses", "分配辅导员管理班级"),
            Map.entry("TeacherController.assignClasses", "指定辅导员管理班级"),""", "OpLog 指定班级")
wr(p, s)

# ---------- 前端 api ----------
p = FRONT + r"\api\index.js"
s = rd(p)
s = rep(s, """  resetPassword: (id) => http.post(`/teachers/${id}/reset-password`)""",
"""  resetPassword: (id) => http.post(`/teachers/${id}/reset-password`),
  classes: (id) => http.get(`/teachers/${id}/classes`),
  saveClasses: (id, classIds) => http.put(`/teachers/${id}/classes`, { classIds })""", "api teacher classes")
wr(p, s)

# ---------- TeachersView ----------
p = FRONT + r"\views\TeachersView.vue"
s = rd(p)
s = rep(s, """        <el-table-column label="操作" width="260" fixed="right">""",
"""        <el-table-column label="操作" width="340" fixed="right">""", "TeachersView 操作列宽")
s = rep(s, """            <el-button link @click="reset(row)">重置密码</el-button>""",
"""            <el-button v-if="row.type === 'COUNSELOR'" link type="warning" @click="openClasses(row)">管理班级</el-button>
            <el-button link @click="reset(row)">重置密码</el-button>""", "TeachersView 管理班级按钮")
s = rep(s, """    <ImportDialog v-model="importVisible" type="teachers" @done="search" />""",
"""    <el-dialog v-model="classVisible" title="指定辅导员管理班级" width="580px">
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

    <ImportDialog v-model="importVisible" type="teachers" @done="search" />""", "TeachersView 班级弹窗")
s = rep(s, """const form = reactive({ name: '', type: 'COURSE', gender: '男', title: '讲师', deptId: null, phone: '' })""",
"""const form = reactive({ name: '', type: 'COURSE', gender: '男', title: '讲师', deptId: null, phone: '' })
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
}""", "TeachersView 班级脚本")
wr(p, s)

io.open(r"D:\JavaClass\Final_Project\tools\_patch_counselor2_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
