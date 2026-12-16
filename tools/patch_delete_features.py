# -*- coding: utf-8 -*-
"""补齐：删除学生时清理账号与残留；教师管理增加删除（有引用则拒绝，提示改用停用）。"""
import io

BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu"
SRC = r"D:\JavaClass\Final_Project\frontend\src"
LOG = []


def rd(rel, root):
    return io.open(root + "\\" + rel, encoding="utf-8").read()


def wr(rel, s, root):
    io.open(root + "\\" + rel, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ---------- 仓储方法 ----------
s = rd("repository\\NotificationRepository.java", BASE)
s = rep(s, "    java.util.Optional<Notification> findByIdAndReceiverUserId(Long id, Long receiverUserId);",
"""    java.util.Optional<Notification> findByIdAndReceiverUserId(Long id, Long receiverUserId);

    /** 删除账号时一并清掉它的站内通知 */
    void deleteByReceiverUserId(Long receiverUserId);""", "NotificationRepository delete")
wr("repository\\NotificationRepository.java", s, BASE)

s = rd("repository\\StudentStatusChangeRepository.java", BASE)
s = rep(s, "    boolean existsByStudent_IdAndStatusIn(Long studentId, List<String> statuses);",
"""    boolean existsByStudent_IdAndStatusIn(Long studentId, List<String> statuses);

    /** 删除教师前的引用检查：是否作为辅导员/教务审核人出现在异动记录里 */
    boolean existsByTeacherAuditor(String teacherAuditor);

    boolean existsByAuditBy(String auditBy);""", "StudentStatusChangeRepository refs")
wr("repository\\StudentStatusChangeRepository.java", s, BASE)

# ---------- StudentService：删除时清理账号与残留 ----------
s = rd("service\\StudentService.java", BASE)
s = rep(s, """    private final com.yunorange.edu.repository.StudentArchiveRepository archiveRepository;
    private final FileStorageService fileStorage;""",
"""    private final com.yunorange.edu.repository.StudentArchiveRepository archiveRepository;
    private final FileStorageService fileStorage;
    private final com.yunorange.edu.repository.NotificationRepository notificationRepository;""", "StudentService 字段")
s = rep(s, """                          com.yunorange.edu.repository.StudentArchiveRepository archiveRepository,
                          FileStorageService fileStorage) {""",
"""                          com.yunorange.edu.repository.StudentArchiveRepository archiveRepository,
                          FileStorageService fileStorage,
                          com.yunorange.edu.repository.NotificationRepository notificationRepository) {""", "StudentService 构造")
s = rep(s, """        this.fileStorage = fileStorage;
    }""",
"""        this.fileStorage = fileStorage;
        this.notificationRepository = notificationRepository;
    }""", "StudentService 赋值")

s = rep(s, """        if (refs > 0) {
            throw new BusinessException(409, "该学生存在成绩/异动/审核/预警记录共 " + refs
                    + " 条，不能删除；建议把学籍状态置为「退学」保留历史");
        }
        studentRepository.delete(s);
    }""",
"""        if (refs > 0) {
            throw new BusinessException(409, "该学生存在成绩/异动/审核/预警记录共 " + refs
                    + " 条，不能删除；建议把学籍状态置为「退学」保留历史。"
                    + "只有刚录入、还没有任何业务记录的学生才能删除");
        }
        // 没有任何业务记录的学生：连同学号登录账号、归档记录、照片与通知一并清理
        Long userId = userRepository.findByUsername(s.getStudentNo()).map(u -> u.getId()).orElse(null);
        List<com.yunorange.edu.domain.StudentArchive> archives =
                archiveRepository.findByStudentIdOrderByArchivedAtDesc(id);
        if (!archives.isEmpty()) {
            archiveRepository.deleteAll(archives);
            archiveRepository.flush();
        }
        if (StringUtils.hasText(s.getPhotoPath())) {
            fileStorage.delete(s.getPhotoPath());
        }
        if (userId != null) {
            notificationRepository.deleteByReceiverUserId(userId);
            notificationRepository.flush();
        }
        studentRepository.delete(s);
        studentRepository.flush();
        if (userId != null) {
            userRepository.deleteById(userId);
        }
    }""", "StudentService 删除清理")
wr("service\\StudentService.java", s, BASE)

# ---------- TeacherService：删除（无引用才允许） ----------
s = rd("service\\TeacherService.java", BASE)
s = rep(s, """    private final ScopeHelper scopeHelper;""",
"""    private final ScopeHelper scopeHelper;
    private final com.yunorange.edu.repository.NotificationRepository notificationRepository;
    private final com.yunorange.edu.repository.StudentStatusChangeRepository changeRepository;""", "TeacherService 字段")
s = rep(s, """                          DepartmentRepository departmentRepository,
                          PasswordEncoder passwordEncoder, ScopeHelper scopeHelper) {""",
"""                          DepartmentRepository departmentRepository,
                          PasswordEncoder passwordEncoder, ScopeHelper scopeHelper,
                          com.yunorange.edu.repository.NotificationRepository notificationRepository,
                          com.yunorange.edu.repository.StudentStatusChangeRepository changeRepository) {""", "TeacherService 构造")
s = rep(s, """        this.scopeHelper = scopeHelper;
    }""",
"""        this.scopeHelper = scopeHelper;
        this.notificationRepository = notificationRepository;
        this.changeRepository = changeRepository;
    }""", "TeacherService 赋值")
s = rep(s, """    @Transactional
    public void resetPassword(Long id) {""",
"""    /**
     * 删除教师：只有「没有任课、没有带班、也没有审批记录」的教师才能删除，
     * 否则一律提示改用停用——历史资料要留痕，不能因为删账号就断链。
     */
    @Transactional
    public void delete(Long id) {
        Teacher t = get(id);
        if (!courseTeacherRepository.findByTeacherId(id).isEmpty()) {
            throw new BusinessException(409, "该教师仍担任课程任课老师，不能删除；请先在教师管理里停用，或先改派课程");
        }
        if (!classAdvisorRepository.findByTeacherId(id).isEmpty()) {
            throw new BusinessException(409, "该教师仍是某班辅导员，不能删除；请先停用或更换辅导员");
        }
        if (changeRepository.existsByTeacherAuditor(t.getName()) || changeRepository.existsByAuditBy(t.getName())) {
            throw new BusinessException(409, "该教师已有异动审批记录，不能删除；请使用停用以保留审批留痕");
        }
        SysUser account = userRepository.findByTeacherId(id).orElse(null);
        if (account != null) {
            notificationRepository.deleteByReceiverUserId(account.getId());
            notificationRepository.flush();
        }
        teacherRepository.delete(t);
        teacherRepository.flush();
        if (account != null) {
            userRepository.delete(account);
        }
    }

    @Transactional
    public void resetPassword(Long id) {""", "TeacherService delete")
wr("service\\TeacherService.java", s, BASE)

# ---------- TeacherController：DELETE ----------
s = rd("web\\TeacherController.java", BASE)
s = rep(s, """    @PutMapping("/{id}/status")""",
"""    @DeleteMapping("/{id}")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "删除教师", description = "仅允许无任课、无带班、无审批记录的教师；否则请用停用")
    public ApiResponse<Void> delete(@PathVariable Long id) {
        teacherService.delete(id);
        return ApiResponse.ok("教师及其账号已删除", null);
    }

    @PutMapping("/{id}/status")""", "TeacherController delete")
wr("web\\TeacherController.java", s, BASE)

# ---------- 操作日志名称 ----------
s = rd("common\\OpLogAspect.java", BASE)
s = rep(s, """            Map.entry("TeacherController.create", "新增教师"),""",
"""            Map.entry("TeacherController.create", "新增教师"),
            Map.entry("TeacherController.delete", "删除教师"),""", "OpLog 删除教师")
wr("common\\OpLogAspect.java", s, BASE)

# ---------- 前端：教师删除 ----------
s = rd("api\\index.js", SRC)
s = rep(s, """  toggle: (id) => http.put(`/teachers/${id}/status`),""",
"""  toggle: (id) => http.put(`/teachers/${id}/status`),
  remove: (id) => http.delete(`/teachers/${id}`),""", "api teacher remove")
wr("api\\index.js", s, SRC)

s = rd("views\\TeachersView.vue", SRC)
s = rep(s, """            <el-button link @click="reset(row)">重置密码</el-button>""",
"""            <el-button link @click="reset(row)">重置密码</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>""", "TeachersView 删除按钮")
s = rep(s, """async function reset(row) {""",
"""async function remove(row) {
  await ElMessageBox.confirm(`确定删除教师「${row.name}（${row.teacherNo}）」及其登录账号吗？有任课、带班或审批记录的教师会被拒绝。`, '删除教师', { type: 'warning' })
  await teacherApi.remove(row.id)
  ElMessage.success('教师及其账号已删除')
  load()
}

async function reset(row) {""", "TeachersView remove 函数")
s = rep(s, "<el-table-column label=\"操作\" width=\"200\" fixed=\"right\">",
        "<el-table-column label=\"操作\" width=\"260\" fixed=\"right\">", "TeachersView 列宽")
wr("views\\TeachersView.vue", s, SRC)

io.open(r"D:\JavaClass\Final_Project\tools\_patch_del_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
