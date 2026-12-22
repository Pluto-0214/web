# -*- coding: utf-8 -*-
"""第 4 批后端：用户增删、院系数据隔离、审批流配置。"""
import io

BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu"
LOG = []


def read(rel):
    return io.open(BASE + "\\" + rel, encoding="utf-8").read()


def write(rel, s):
    io.open(BASE + "\\" + rel, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ---------- A. SysUser.deptId ----------
s = read("domain\\SysUser.java")
s = rep(s, """    /** 教师账号关联的 teacher.id，学生/管理员为 null */
    @Column(name = "teacher_id")
    private Long teacherId;""",
"""    /** 教师账号关联的 teacher.id，学生/管理员为 null */
    @Column(name = "teacher_id")
    private Long teacherId;

    /** 所属院系：非空且不是管理员时，该账号只能看本院数据 */
    @Column(name = "dept_id")
    private Long deptId;""", "SysUser deptId")
write("domain\\SysUser.java", s)

# ---------- B. Dtos ----------
s = read("dto\\Dtos.java")
s = rep(s, """    public record UserRow(Long id, String username, String realName, String roleCode, String roleName,
                          Integer status, Integer failCount, String lockUntil, String createdAt) {
    }

    /** 修改角色 / 启停用 */
    public record UserUpdate(String roleCode, Integer status) {
    }""",
"""    public record UserRow(Long id, String username, String realName, String roleCode, String roleName,
                          Integer status, Integer failCount, String lockUntil, String createdAt,
                          Long deptId, String deptName) {
    }

    /** 修改角色 / 启停用 / 调整院系 */
    public record UserUpdate(String roleCode, Integer status, Long deptId) {
    }

    /** 新增用户账号 */
    public record UserCreate(String username, String realName, String roleCode, Long deptId) {
    }

    /** 角色行（RBAC 三表） */
    public record RoleRow(String roleCode, String roleName, String description, List<String> permissions) {
    }

    /** 权限行 */
    public record PermissionRow(String code, String name, String module) {
    }

    /** 审批环节行 */
    public record ApprovalStageRow(String stageCode, Integer seq, String stageName, String roleCodes,
                                   Integer enabled) {
    }""", "Dtos 用户/角色/审批")
write("dto\\Dtos.java", s)

# ---------- C. UserService ----------
s = read("service\\UserService.java")
s = rep(s, """    private final SysUserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final PermissionService permissionService;

    public UserService(SysUserRepository userRepository, PasswordEncoder passwordEncoder,
                       PermissionService permissionService) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.permissionService = permissionService;
    }""",
"""    private final SysUserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final PermissionService permissionService;
    private final com.yunorange.edu.repository.DepartmentRepository departmentRepository;
    private final com.yunorange.edu.repository.StudentRepository studentRepository;
    private final CurrentUser currentUser;

    public UserService(SysUserRepository userRepository, PasswordEncoder passwordEncoder,
                       PermissionService permissionService,
                       com.yunorange.edu.repository.DepartmentRepository departmentRepository,
                       com.yunorange.edu.repository.StudentRepository studentRepository,
                       CurrentUser currentUser) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.permissionService = permissionService;
        this.departmentRepository = departmentRepository;
        this.studentRepository = studentRepository;
        this.currentUser = currentUser;
    }""", "UserService 构造")

s = rep(s, """        if (StringUtils.hasText(req.roleCode())) {
            if (!ROLES.contains(req.roleCode())) {
                throw new BusinessException("角色只能是：" + String.join(" / ", ROLES));
            }
            user.setRoleCode(req.roleCode());
        }""",
"""        if (StringUtils.hasText(req.roleCode())) {
            if (!permissionService.roleCodes().contains(req.roleCode())) {
                throw new BusinessException("角色不存在：" + req.roleCode());
            }
            user.setRoleCode(req.roleCode());
        }
        if (req.deptId() != null) {
            user.setDeptId(req.deptId() == 0 ? null : req.deptId());
        }""", "UserService update")

s = rep(s, """    /** 重置为初始密码（BCrypt 存储） */""",
"""    /** 新增用户账号（不属于学生/教师的独立管理类账号） */
    @Transactional
    public Dtos.UserRow create(Dtos.UserCreate req) {
        if (req == null || !StringUtils.hasText(req.username()) || !StringUtils.hasText(req.realName())) {
            throw new BusinessException("请输入账号与姓名");
        }
        String username = req.username().trim();
        if (userRepository.existsByUsername(username)) {
            throw new BusinessException(409, "账号已存在：" + username);
        }
        String role = req.roleCode();
        if (!StringUtils.hasText(role) || !permissionService.roleCodes().contains(role)) {
            throw new BusinessException("角色不存在：" + role);
        }
        SysUser u = new SysUser();
        u.setUsername(username);
        u.setPassword(passwordEncoder.encode(DEFAULT_PASSWORD));
        u.setRealName(req.realName().trim());
        u.setRoleCode(role);
        u.setMustChangePassword(1);
        u.setStatus(1);
        u.setDeptId(req.deptId());
        userRepository.save(u);
        return toRow(u);
    }

    /** 删除账号：学生/教师账号必须从学籍/教师管理里操作；不能删自己或内置管理员 */
    @Transactional
    public void delete(Long id) {
        SysUser u = get(id);
        if ("admin".equals(u.getUsername())) {
            throw new BusinessException(409, "内置管理员账号不能删除");
        }
        if (u.getId().equals(currentUser.id())) {
            throw new BusinessException(409, "不能删除当前登录的账号");
        }
        if (u.getTeacherId() != null) {
            throw new BusinessException(409, "该账号关联教师，请在「教师管理」中停用，不要直接删除");
        }
        if (studentRepository.findByStudentNo(u.getUsername()).isPresent()) {
            throw new BusinessException(409, "该账号关联学籍，请在「学籍档案」中处理，不要直接删除");
        }
        userRepository.delete(u);
    }

    /** 重置为初始密码（BCrypt 存储） */""", "UserService create/delete")

s = rep(s, """    private Dtos.UserRow toRow(SysUser u) {
        return new Dtos.UserRow(u.getId(), u.getUsername(), u.getRealName(), u.getRoleCode(),
                permissionService.roleName(u.getRoleCode()), u.getStatus(), u.getFailCount(),
                u.getLockUntil() == null ? null : TIME_FMT.format(u.getLockUntil()),
                u.getCreatedAt() == null ? null : TIME_FMT.format(u.getCreatedAt()));
    }""",
"""    private Dtos.UserRow toRow(SysUser u) {
        String deptName = null;
        if (u.getDeptId() != null) {
            deptName = departmentRepository.findById(u.getDeptId())
                    .map(d -> d.getDeptName()).orElse(null);
        }
        return new Dtos.UserRow(u.getId(), u.getUsername(), u.getRealName(), u.getRoleCode(),
                permissionService.roleName(u.getRoleCode()), u.getStatus(), u.getFailCount(),
                u.getLockUntil() == null ? null : TIME_FMT.format(u.getLockUntil()),
                u.getCreatedAt() == null ? null : TIME_FMT.format(u.getCreatedAt()),
                u.getDeptId(), deptName);
    }""", "UserService toRow")
write("service\\UserService.java", s)

# ---------- D. UserController 新增/删除 ----------
s = read("web\\UserController.java")
s = rep(s, """    @PutMapping("/{id}")""",
"""    @PostMapping
    @PreAuthorize("hasRole('ADMIN')")
    @Operation(summary = "新增用户账号")
    public ApiResponse<Dtos.UserRow> create(@RequestBody Dtos.UserCreate req) {
        return ApiResponse.ok("已新增账号（初始密码 123456）", userService.create(req));
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    @Operation(summary = "删除用户账号", description = "学生/教师账号请从学籍/教师管理中处理")
    public ApiResponse<Void> delete(@PathVariable Long id) {
        userService.delete(id);
        return ApiResponse.ok("账号已删除", null);
    }

    @PutMapping("/{id}")""", "UserController 新增/删除")
write("web\\UserController.java", s)

# ---------- E. StatusChangeService：审批流 + 院系范围 ----------
s = read("service\\StatusChangeService.java")
s = rep(s, """    private final TeacherService teacherService;
    private final NotificationService notificationService;
    private final CurrentUser currentUser;

    public StatusChangeService(StudentStatusChangeRepository changeRepository,
                               StudentRepository studentRepository,
                               SysUserRepository userRepository,
                               TeacherService teacherService,
                               NotificationService notificationService,
                               CurrentUser currentUser) {""",
"""    private final TeacherService teacherService;
    private final NotificationService notificationService;
    private final CurrentUser currentUser;
    private final com.yunorange.edu.repository.ApprovalStageRepository approvalStageRepository;
    private final ScopeHelper scopeHelper;

    public StatusChangeService(StudentStatusChangeRepository changeRepository,
                               StudentRepository studentRepository,
                               SysUserRepository userRepository,
                               TeacherService teacherService,
                               NotificationService notificationService,
                               CurrentUser currentUser,
                               com.yunorange.edu.repository.ApprovalStageRepository approvalStageRepository,
                               ScopeHelper scopeHelper) {""", "StatusChangeService 构造")
s = rep(s, """        this.notificationService = notificationService;
        this.currentUser = currentUser;
    }""",
"""        this.notificationService = notificationService;
        this.currentUser = currentUser;
        this.approvalStageRepository = approvalStageRepository;
        this.scopeHelper = scopeHelper;
    }""", "StatusChangeService 赋值")

s = rep(s, """        final List<Long> classes = scopeClassIds;
        final Long studentId = scopeStudentId;""",
"""        final List<Long> classes = scopeClassIds;
        final Long studentId = scopeStudentId;
        final Long deptScope = scopeHelper.deptId();""", "StatusChangeService dept 变量")
s = rep(s, """            if (studentId != null) {
                ps.add(cb.equal(root.get("student").get("id"), studentId));
            }
            return cb.and(ps.toArray(new Predicate[0]));""",
"""            if (studentId != null) {
                ps.add(cb.equal(root.get("student").get("id"), studentId));
            }
            if (deptScope != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), deptScope));
            }
            return cb.and(ps.toArray(new Predicate[0]));""", "StatusChangeService dept 条件")

s = rep(s, """        c.setStatus("PENDING_TEACHER");
        c.setApplyTime(LocalDateTime.now());""",
"""        // 审批流配置：辅导员环节关闭时直接进入待院系教务终审
        boolean teacherStage = stageEnabled("TEACHER");
        c.setStatus(teacherStage ? "PENDING_TEACHER" : "PENDING_AFFAIRS");
        c.setApplyTime(LocalDateTime.now());""", "submit 审批流")

s = rep(s, """        Student s = c.getStudent();
        Long counselorUserId = teacherService.counselorUserIdOfClass(s.getClassInfo().getId());
        notificationService.changeSubmitted(s.getName(), c.getChangeType(), c.getId(), counselorUserId,
                "申请原因：" + c.getReason() + "。请辅导员先在「异动审批」中审核，再提交院系教务终审。");
        return toRow(c);""",
"""        Student s = c.getStudent();
        if (teacherStage) {
            Long counselorUserId = teacherService.counselorUserIdOfClass(s.getClassInfo().getId());
            notificationService.changeSubmitted(s.getName(), c.getChangeType(), c.getId(), counselorUserId,
                    "申请原因：" + c.getReason() + "。请辅导员先在「异动审批」中审核，再提交院系教务终审。");
        } else {
            notificationService.notifyAllAffairs("CHANGE_SUBMITTED", s.getName() + " 提交了" + c.getChangeType() + "申请",
                    "申请原因：" + c.getReason() + "。请在「异动审批」中终审。", "CHANGE", c.getId());
        }
        return toRow(c);""", "submit 通知分流")

s = rep(s, """        // 辅导员只能审自己班的学生
        Long classId = c.getStudent().getClassInfo().getId();""",
"""        requireStageRole("TEACHER");
        // 辅导员只能审自己班的学生
        Long classId = c.getStudent().getClassInfo().getId();""", "teacherAudit 角色校验")

s = rep(s, """        // 院系教务终审""", """        // 院系教务终审""", "noop")

s = rep(s, """    private StudentStatusChange get(Long id) {""",
"""    private ApprovalStage stage(String code) {
        return approvalStageRepository.findById(code).orElse(null);
    }

    private boolean stageEnabled(String code) {
        ApprovalStage s = stage(code);
        return s == null || (s.getEnabled() != null && s.getEnabled() == 1);
    }

    private void requireStageRole(String code) {
        ApprovalStage s = stage(code);
        if (s == null) {
            throw new BusinessException("审批环节未配置：" + code);
        }
        if (s.getEnabled() == null || s.getEnabled() != 1) {
            throw new BusinessException(409, s.getStageName() + "环节已停用，无需由你处理");
        }
        List<String> allowed = java.util.Arrays.stream(s.getRoleCodes().split(","))
                .map(String::trim).filter(StringUtils::hasText).toList();
        if (!allowed.contains(currentUser.role())) {
            throw new BusinessException(403, "当前角色无权处理「" + s.getStageName() + "」环节");
        }
    }

    private StudentStatusChange get(Long id) {""", "StatusChangeService 环节方法")

# audit 方法开头加角色校验：在 audit 方法第一行后插
s = rep(s, """    public Dtos.StatusChangeRow audit(Long id, Dtos.AuditRequest req, String auditor) {
        StudentStatusChange c = get(id);""",
"""    public Dtos.StatusChangeRow audit(Long id, Dtos.AuditRequest req, String auditor) {
        requireStageRole("AFFAIRS");
        StudentStatusChange c = get(id);""", "audit 角色校验")
write("service\\StatusChangeService.java", s)

# ---------- F. StatusChangeController：环节权限交给 Service 判断 ----------
s = read("web\\StatusChangeController.java")
s = rep(s, """    @PostMapping("/{id}/teacher-audit")
    @PreAuthorize("hasAnyRole('COUNSELOR','ADMIN')")""",
"""    @PostMapping("/{id}/teacher-audit")
    @PreAuthorize("isAuthenticated()")""", "teacher-audit 权限")
s = rep(s, """    @PostMapping("/{id}/audit")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")""",
"""    @PostMapping("/{id}/audit")
    @PreAuthorize("isAuthenticated()")""", "audit 权限")
write("web\\StatusChangeController.java", s)

# ---------- G. StudentService：院系范围 ----------
s = read("service\\StudentService.java")
s = rep(s, """    private final TeacherService teacherService;
    private final org.springframework.security.crypto.password.PasswordEncoder passwordEncoder;""",
"""    private final TeacherService teacherService;
    private final org.springframework.security.crypto.password.PasswordEncoder passwordEncoder;
    private final ScopeHelper scopeHelper;""", "StudentService 字段")
s = rep(s, """                          TeacherService teacherService,
                          org.springframework.security.crypto.password.PasswordEncoder passwordEncoder) {""",
"""                          TeacherService teacherService,
                          org.springframework.security.crypto.password.PasswordEncoder passwordEncoder,
                          ScopeHelper scopeHelper) {""", "StudentService 构造")
s = rep(s, """        this.passwordEncoder = passwordEncoder;
    }""",
"""        this.passwordEncoder = passwordEncoder;
        this.scopeHelper = scopeHelper;
    }""", "StudentService 赋值")
s = rep(s, """            if (scopeStudent != null) {
                predicates.add(cb.equal(root.get("id"), scopeStudent));
            }
            return cb.and(predicates.toArray(new Predicate[0]));""",
"""            if (scopeStudent != null) {
                predicates.add(cb.equal(root.get("id"), scopeStudent));
            }
            Long scopedDept = scopeHelper.deptId();
            if (scopedDept != null) {
                predicates.add(cb.equal(root.get("classInfo").get("major").get("dept").get("id"), scopedDept));
            }
            return cb.and(predicates.toArray(new Predicate[0]));""", "StudentService spec")
s = rep(s, """            if (classId == null || !classes.contains(classId)) {
                throw new BusinessException(403, "只能查看本班学生的档案");
            }
        }
    }""",
"""            if (classId == null || !classes.contains(classId)) {
                throw new BusinessException(403, "只能查看本班学生的档案");
            }
        }
        Long scopedDept = scopeHelper.deptId();
        if (scopedDept != null) {
            Long deptId = s.getClassInfo() == null || s.getClassInfo().getMajor() == null
                    || s.getClassInfo().getMajor().getDept() == null ? null
                    : s.getClassInfo().getMajor().getDept().getId();
            if (!scopedDept.equals(deptId)) {
                throw new BusinessException(403, "只能查看本院学生的档案");
            }
        }
    }""", "StudentService 读权限")
write("service\\StudentService.java", s)

# ---------- H. WarningService：院系范围 ----------
s = read("service\\WarningService.java")
s = rep(s, """    private final com.yunorange.edu.repository.SysUserRepository userRepository;
    private final SettingService settingService;""",
"""    private final com.yunorange.edu.repository.SysUserRepository userRepository;
    private final SettingService settingService;
    private final ScopeHelper scopeHelper;""", "WarningService 字段")
s = rep(s, """                          com.yunorange.edu.repository.SysUserRepository userRepository,
                          SettingService settingService) {""",
"""                          com.yunorange.edu.repository.SysUserRepository userRepository,
                          SettingService settingService, ScopeHelper scopeHelper) {""", "WarningService 构造")
s = rep(s, """        this.settingService = settingService;
    }""",
"""        this.settingService = settingService;
        this.scopeHelper = scopeHelper;
    }""", "WarningService 赋值")
s = rep(s, """        Specification<WarningRecord> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (StringUtils.hasText(status)) {""",
"""        final Long deptScope = scopeHelper.deptId();
        Specification<WarningRecord> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (deptScope != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), deptScope));
            }
            if (StringUtils.hasText(status)) {""", "WarningService spec")
write("service\\WarningService.java", s)

# ---------- I. ScoreService：院系范围 ----------
s = read("service\\ScoreService.java")
s = rep(s, """    private final com.yunorange.edu.repository.ScoreChangeLogRepository changeLogRepository;
    private final com.yunorange.edu.repository.StudentRepository studentRepository;""",
"""    private final com.yunorange.edu.repository.ScoreChangeLogRepository changeLogRepository;
    private final com.yunorange.edu.repository.StudentRepository studentRepository;
    private final ScopeHelper scopeHelper;""", "ScoreService 字段")
s = rep(s, """                        com.yunorange.edu.repository.ScoreChangeLogRepository changeLogRepository,
                        com.yunorange.edu.repository.StudentRepository studentRepository) {""",
"""                        com.yunorange.edu.repository.ScoreChangeLogRepository changeLogRepository,
                        com.yunorange.edu.repository.StudentRepository studentRepository,
                        ScopeHelper scopeHelper) {""", "ScoreService 构造")
s = rep(s, """        this.studentRepository = studentRepository;
    }""",
"""        this.studentRepository = studentRepository;
        this.scopeHelper = scopeHelper;
    }""", "ScoreService 赋值")
s = rep(s, """        final List<Long> classes = scopeClassIds;

        Specification<Score> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (StringUtils.hasText(keyword)) {""",
"""        final List<Long> classes = scopeClassIds;
        final Long deptScope = scopeHelper.deptId();

        Specification<Score> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (deptScope != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), deptScope));
            }
            if (StringUtils.hasText(keyword)) {""", "ScoreService spec")
write("service\\ScoreService.java", s)

# ---------- J. TeacherService：院系范围 ----------
s = read("service\\TeacherService.java")
s = rep(s, """    private final DepartmentRepository departmentRepository;
    private final PasswordEncoder passwordEncoder;""",
"""    private final DepartmentRepository departmentRepository;
    private final PasswordEncoder passwordEncoder;
    private final ScopeHelper scopeHelper;""", "TeacherService 字段")
s = rep(s, """                          DepartmentRepository departmentRepository,
                          PasswordEncoder passwordEncoder) {""",
"""                          DepartmentRepository departmentRepository,
                          PasswordEncoder passwordEncoder, ScopeHelper scopeHelper) {""", "TeacherService 构造")
s = rep(s, """        this.passwordEncoder = passwordEncoder;
    }""",
"""        this.passwordEncoder = passwordEncoder;
        this.scopeHelper = scopeHelper;
    }""", "TeacherService 赋值")
s = rep(s, """        Specification<Teacher> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (StringUtils.hasText(keyword)) {""",
"""        final Long deptScope = scopeHelper.deptId();
        Specification<Teacher> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (deptScope != null) {
                ps.add(cb.equal(root.get("deptId"), deptScope));
            }
            if (StringUtils.hasText(keyword)) {""", "TeacherService spec")
write("service\\TeacherService.java", s)

# ---------- K. GraduationService：院系范围 ----------
s = read("service\\GraduationService.java")
s = rep(s, """    private final NotificationService notificationService;
    private final CurrentUser currentUser;""",
"""    private final NotificationService notificationService;
    private final CurrentUser currentUser;
    private final ScopeHelper scopeHelper;""", "GraduationService 字段")
s = rep(s, """                             NotificationService notificationService, CurrentUser currentUser) {""",
"""                             NotificationService notificationService, CurrentUser currentUser,
                             ScopeHelper scopeHelper) {""", "GraduationService 构造")
s = rep(s, """        this.notificationService = notificationService;
        this.currentUser = currentUser;
    }""",
"""        this.notificationService = notificationService;
        this.currentUser = currentUser;
        this.scopeHelper = scopeHelper;
    }""", "GraduationService 赋值")
s = rep(s, """        TrainingPlan plan = planRepository.findByMajor_IdAndGrade(majorId, grade)
                .orElseThrow(() -> new BusinessException("该专业年级还没有配置培养方案"));""",
"""        TrainingPlan plan = planRepository.findByMajor_IdAndGrade(majorId, grade)
                .orElseThrow(() -> new BusinessException("该专业年级还没有配置培养方案"));
        Long scopedDept = scopeHelper.deptId();
        if (scopedDept != null && (plan.getMajor() == null || plan.getMajor().getDept() == null
                || !scopedDept.equals(plan.getMajor().getDept().getId()))) {
            throw new BusinessException(403, "只能预审本院专业的培养方案");
        }""", "GraduationService batch 范围")
s = rep(s, """            List<Predicate> ps = new ArrayList<>();
            if (StringUtils.hasText(result)) {
                ps.add(cb.equal(root.get("result"), result));
            }""",
"""            List<Predicate> ps = new ArrayList<>();
            Long scopedDept = scopeHelper.deptId();
            if (scopedDept != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), scopedDept));
            }
            if (StringUtils.hasText(result)) {
                ps.add(cb.equal(root.get("result"), result));
            }""", "GraduationService spec")
write("service\\GraduationService.java", s)

io.open(r"D:\JavaClass\Final_Project\tools\_patch_batch4_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
