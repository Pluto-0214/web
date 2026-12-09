import io

P = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu\service\StudentService.java"
s = io.open(P, encoding="utf-8").read()

# 1) 依赖：加 CurrentUser / TeacherService / PasswordEncoder
s = s.replace("""    private final com.yunorange.edu.repository.WarningRecordRepository warningRepository;""",
"""    private final com.yunorange.edu.repository.WarningRecordRepository warningRepository;
    private final CurrentUser currentUser;
    private final TeacherService teacherService;
    private final org.springframework.security.crypto.password.PasswordEncoder passwordEncoder;""")

s = s.replace("""                          com.yunorange.edu.repository.WarningRecordRepository warningRepository) {""",
"""                          com.yunorange.edu.repository.WarningRecordRepository warningRepository,
                          CurrentUser currentUser,
                          TeacherService teacherService,
                          org.springframework.security.crypto.password.PasswordEncoder passwordEncoder) {""")

s = s.replace("""        this.warningRepository = warningRepository;
    }""",
"""        this.warningRepository = warningRepository;
        this.currentUser = currentUser;
        this.teacherService = teacherService;
        this.passwordEncoder = passwordEncoder;
    }

    /** 当前登录人的数据范围：辅导员=本班，学生=本人，教务/管理员=全部 */
    private List<Long> scopeClassIds() {
        String role = currentUser.role();
        if (!"COUNSELOR".equals(role)) {
            return null;
        }
        return teacherService.classIdsOfTeacher(currentUser.teacherId());
    }

    private Long scopeStudentId() {
        if (!"STUDENT".equals(currentUser.role())) {
            return null;
        }
        return studentRepository.findByUserId(currentUser.id()).map(Student::getId).orElse(-1L);
    }

    private void checkReadable(Student s) {
        String role = currentUser.role();
        if ("STUDENT".equals(role)) {
            Long own = studentRepository.findByUserId(currentUser.id()).map(Student::getId).orElse(-1L);
            if (!own.equals(s.getId())) {
                throw new BusinessException(403, "只能查看自己的学籍档案");
            }
        } else if ("COUNSELOR".equals(role)) {
            List<Long> classes = teacherService.classIdsOfTeacher(currentUser.teacherId());
            Long classId = s.getClassInfo() == null ? null : s.getClassInfo().getId();
            if (classId == null || !classes.contains(classId)) {
                throw new BusinessException(403, "只能查看本班学生的档案");
            }
        }
    }""")

# 2) page()：套数据范围
s = s.replace("""        Page<Student> pageData = studentRepository.findAll(buildSpec(keyword, classId, majorId, status),
                PageRequest.of(safePage - 1, safeSize, Sort.by("studentNo")));""",
"""        List<Long> scopeClasses = scopeClassIds();
        if (scopeClasses != null && scopeClasses.isEmpty()) {
            return PageResult.of(List.of(), 0, safePage, safeSize);
        }
        Page<Student> pageData = studentRepository.findAll(
                buildSpec(keyword, classId, majorId, status, scopeClasses, scopeStudentId()),
                PageRequest.of(safePage - 1, safeSize, Sort.by("studentNo")));""")

# 3) buildSpec 增加范围参数
s = s.replace("""    private Specification<Student> buildSpec(String keyword, Long classId, Long majorId, String status) {""",
"""    private Specification<Student> buildSpec(String keyword, Long classId, Long majorId, String status,
                                             List<Long> scopeClasses, Long scopeStudent) {""")

s = s.replace("""            if (StringUtils.hasText(status)) {
                predicates.add(cb.equal(root.get("status"), status));
            }
            return cb.and(predicates.toArray(new Predicate[0]));""",
"""            if (StringUtils.hasText(status)) {
                predicates.add(cb.equal(root.get("status"), status));
            }
            if (scopeClasses != null) {
                predicates.add(root.get("classInfo").get("id").in(scopeClasses));
            }
            if (scopeStudent != null) {
                predicates.add(cb.equal(root.get("id"), scopeStudent));
            }
            return cb.and(predicates.toArray(new Predicate[0]));""")

# 4) listAll（导出）也要套范围
s = s.replace("""        List<Student> students = studentRepository.findAll(buildSpec(keyword, classId, majorId, status),
                Sort.by("studentNo"));""",
"""        List<Student> students = studentRepository.findAll(
                buildSpec(keyword, classId, majorId, status, scopeClassIds(), scopeStudentId()),
                Sort.by("studentNo"));""")

# 5) detail()：加读权限校验
s = s.replace("""        Student student = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        ClassInfo clazz = classInfoRepository.findAllWithMajor().stream()""",
"""        Student student = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        checkReadable(student);
        ClassInfo clazz = classInfoRepository.findAllWithMajor().stream()""")

# 6) create()：同时开登录账号（首登必须改密）
s = s.replace("""        Student s = new Student();
        apply(s, req);
        studentRepository.save(s);
        return toRow(s, classInfoRepository.findById(req.classId()).orElseThrow());""",
"""        Student s = new Student();
        apply(s, req);
        ClassInfo clazz = classInfoRepository.findById(req.classId()).orElseThrow();
        openAccount(s);
        studentRepository.save(s);
        return toRow(s, clazz);""")

s = s.replace("""    @Transactional
    public Dtos.StudentRow update(Long id, Dtos.StudentSaveRequest req) {""",
"""    /** 新建学籍时同步开一个登录账号：账号=学号，初始密码 123456，首次登录必须改密完成注册 */
    private void openAccount(Student s) {
        if (userRepository.existsByUsername(s.getStudentNo())) {
            return;
        }
        com.yunorange.edu.domain.SysUser u = new com.yunorange.edu.domain.SysUser();
        u.setUsername(s.getStudentNo());
        u.setPassword(passwordEncoder.encode("123456"));
        u.setRealName(s.getName());
        u.setRoleCode("STUDENT");
        u.setMustChangePassword(1);
        u.setStatus(1);
        userRepository.save(u);
        s.setUserId(u.getId());
    }

    @Transactional
    public Dtos.StudentRow update(Long id, Dtos.StudentSaveRequest req) {""")

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("StudentService 已改造")
