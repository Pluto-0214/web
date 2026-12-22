# -*- coding: utf-8 -*-
"""第 3 批后端：成绩发布、多轮成绩、预警阈值配置、预审公开与申诉。"""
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


# ---------- 1. Score 实体：发布标记 ----------
s = read("domain\\Score.java")
s = rep(s, """    @Column(name = "exam_type", nullable = false, length = 10)
    private String examType = "正考";""",
"""    @Column(name = "exam_type", nullable = false, length = 10)
    private String examType = "正考";

    /** 1=已发布（学生与学分/预警/毕业计算可见），0=未发布 */
    @Column(nullable = false)
    private Integer published = 0;

    @Column(name = "published_at")
    private LocalDateTime publishedAt;""", "Score published 字段")
write("domain\\Score.java", s)

# ---------- 2. ScoreRepository：发布/多轮查询 ----------
s = read("repository\\ScoreRepository.java")
s = rep(s, """    /** 新增成绩时检查同一学生/课程/学期是否已有记录 */
    boolean existsByStudent_IdAndCourse_IdAndSemester(Long studentId, Long courseId, String semester);""",
"""    /** 新增成绩时检查同一学生/课程/学期/考试类型是否已有记录 */
    boolean existsByStudent_IdAndCourse_IdAndSemesterAndExamType(Long studentId, Long courseId, String semester, String examType);

    java.util.Optional<Score> findByStudent_IdAndCourse_IdAndSemesterAndExamType(
            Long studentId, Long courseId, String semester, String examType);

    /** 学生端学分/GPA 只看已发布的成绩 */
    @Query("select s from Score s join fetch s.course where s.student.id = ?1 and s.published = 1 order by s.semester, s.course.courseNo")
    List<Score> findByStudentIdWithCoursePublished(Long studentId);

    /** 预警生成只看某学期已发布的成绩 */
    List<Score> findBySemesterAndPublished(String semester, Integer published);

    /** 按课程 + 学期批量发布 / 取消发布 */
    @org.springframework.data.jpa.repository.Modifying
    @Query("update Score s set s.published = ?3, s.publishedAt = current_timestamp where s.course.id = ?1 and s.semester = ?2")
    int updatePublished(Long courseId, String semester, Integer published);""", "ScoreRepository 新方法")
write("repository\\ScoreRepository.java", s)

# ---------- 3. CreditService：只统计已发布成绩 ----------
s = read("service\\CreditService.java")
s = rep(s, "for (Score s : scoreRepository.findByStudentIdWithCourse(studentId)) {",
        "for (Score s : scoreRepository.findByStudentIdWithCoursePublished(studentId)) {", "CreditService published")
write("service\\CreditService.java", s)

# ---------- 4. 预警规则可配置 + 只看已发布 + 多轮取最优 ----------
s = read("service\\WarningService.java")
s = rep(s, """    private final TeacherService teacherService;
    private final NotificationService notificationService;
    private final com.yunorange.edu.repository.SysUserRepository userRepository;""",
"""    private final TeacherService teacherService;
    private final NotificationService notificationService;
    private final com.yunorange.edu.repository.SysUserRepository userRepository;
    private final SettingService settingService;""", "WarningService 字段")
s = rep(s, """                          TeacherService teacherService, NotificationService notificationService,
                          com.yunorange.edu.repository.SysUserRepository userRepository) {""",
"""                          TeacherService teacherService, NotificationService notificationService,
                          com.yunorange.edu.repository.SysUserRepository userRepository,
                          SettingService settingService) {""", "WarningService 构造")
s = rep(s, """        this.userRepository = userRepository;
    }""",
"""        this.userRepository = userRepository;
        this.settingService = settingService;
    }""", "WarningService 赋值")

s = rep(s, """        // ---------- 规则一：同 semester 挂科 ≥ 2 门 ----------
        Map<Long, Integer> failCount = new HashMap<>();
        Map<Long, Student> studentRef = new HashMap<>();
        for (Score s : scoreRepository.findBySemester(semester)) {
            if (s.getIsPass() != null && s.getIsPass() == 0) {
                Long sid = s.getStudent().getId();
                failCount.merge(sid, 1, Integer::sum);
                studentRef.put(sid, s.getStudent());
            }
        }""",
"""        // ---------- 规则一：同 semester 挂科 ≥ 阈值，一门课多轮成绩取最高 ----------
        int failThreshold = settingService.intValue(SettingService.WARN_FAIL_COUNT, 2);
        Map<String, Score> bestPerCourse = new HashMap<>();
        for (Score s : scoreRepository.findBySemesterAndPublished(semester, 1)) {
            String key = s.getStudent().getId() + "-" + s.getCourse().getId();
            bestPerCourse.merge(key, s, (a, b) -> b.getTotalScore() > a.getTotalScore() ? b : a);
        }
        Map<Long, Integer> failCount = new HashMap<>();
        Map<Long, Student> studentRef = new HashMap<>();
        for (Score s : bestPerCourse.values()) {
            if (s.getIsPass() != null && s.getIsPass() == 0) {
                Long sid = s.getStudent().getId();
                failCount.merge(sid, 1, Integer::sum);
                studentRef.put(sid, s.getStudent());
            }
        }""", "预警规则一")
s = rep(s, """        for (Map.Entry<Long, Integer> e : failCount.entrySet()) {
            if (e.getValue() >= 2) {""",
"""        for (Map.Entry<Long, Integer> e : failCount.entrySet()) {
            if (e.getValue() >= failThreshold) {""", "预警阈值比较")
s = rep(s, """    private static final double CREDIT_GAP = 10;""", "", "删除硬编码学分差常量")
s = rep(s, """        // ---------- 规则二：学分进度落后 ≥ 10 ----------
        for (Student s : studentRepository.findAll()) {
            Dtos.CreditSummary cs = creditService.summary(s.getId());
            if (cs.requiredCredit() > 0 && cs.requiredCredit() - cs.earnedCredit() >= CREDIT_GAP) {""",
"""        // ---------- 规则二：学分进度落后 ≥ 阈值 ----------
        double creditGap = settingService.doubleValue(SettingService.WARN_CREDIT_GAP, 10);
        for (Student s : studentRepository.findAll()) {
            Dtos.CreditSummary cs = creditService.summary(s.getId());
            if (cs.requiredCredit() > 0 && cs.requiredCredit() - cs.earnedCredit() >= creditGap) {""", "预警规则二")
write("service\\WarningService.java", s)

# ---------- 5. Dtos 增补/修改 ----------
s = read("dto\\Dtos.java")
s = rep(s, """    public record ScoreEntryRow(Long scoreId, Long courseId, String courseName, String studentNo,
                                String semester, Double totalScore, Double gradePoint, Integer isPass) {
    }""",
"""    public record ScoreEntryRow(Long scoreId, Long courseId, String courseName, String studentNo,
                                String semester, Double totalScore, Double gradePoint, Integer isPass,
                                Integer published) {
    }

    /** 发布/取消发布请求 */
    public record PublishRequest(Long courseId, String semester, Boolean published) {
    }""", "Dtos ScoreEntryRow")
s = rep(s, """    public record ScoreViewRow(Long scoreId, String studentNo, String studentName, String className,
                               String courseNo, String courseName, String semester,
                               Double totalScore, Double gradePoint, Integer isPass) {
    }""",
"""    public record ScoreViewRow(Long scoreId, String studentNo, String studentName, String className,
                               String courseNo, String courseName, String semester,
                               Double totalScore, Double gradePoint, Integer isPass, Integer published) {
    }""", "Dtos ScoreViewRow")
s = rep(s, """    public record MetaData(List<Option> depts, List<Option> majors, List<Option> classes,
                           List<String> changeTypes, List<String> semesters) {
    }""",
"""    public record MetaData(List<Option> depts, List<Option> majors, List<Option> classes,
                           List<String> changeTypes, List<String> semesters, List<Option> courses) {
    }

    /** 系统配置行 */
    public record SettingRow(String key, String value, String description) {
    }

    /** 毕业预审申诉行 */
    public record GraduationAppealRow(Long id, Long auditId, Long studentId, String studentNo,
                                      String studentName, String reason, String status, String reply,
                                      String createdAt, String handledBy, String handledAt) {
    }

    public record GraduationAppealRequest(Long auditId, String reason) {
    }

    public record AppealHandleRequest(String status, String reply) {
    }""", "Dtos MetaData/Setting/Appeal")
write("dto\\Dtos.java", s)

# ---------- 6. ScoreService：发布标记、多轮、发布接口 ----------
s = read("service\\ScoreService.java")
s = rep(s, """        return scoreRepository.findByCourseIdWithStudent(courseId).stream()
                .map(s -> new Dtos.ScoreEntryRow(s.getId(), courseId, s.getCourse().getCourseName(),
                        s.getStudent().getStudentNo(), s.getSemester(),
                        s.getTotalScore(), s.getGradePoint(), s.getIsPass()))
                .toList();""",
"""        return scoreRepository.findByCourseIdWithStudent(courseId).stream()
                .map(s -> new Dtos.ScoreEntryRow(s.getId(), courseId, s.getCourse().getCourseName(),
                        s.getStudent().getStudentNo(), s.getSemester(),
                        s.getTotalScore(), s.getGradePoint(), s.getIsPass(), s.getPublished()))
                .toList();""", "ScoreService entryRows published")

s = rep(s, """        s.setTotalScore(rounded);
        s.setGradePoint(pass ? CreditService.round2((rounded - 50) / 10.0) : 0);
        s.setIsPass(pass ? 1 : 0);
        scoreRepository.save(s);

        // 留痕：只有分数真的变了才记，避免「点一次保存就多一条」""",
"""        s.setTotalScore(rounded);
        s.setGradePoint(pass ? CreditService.round2((rounded - 50) / 10.0) : 0);
        s.setIsPass(pass ? 1 : 0);
        // 改分后必须先重新发布，学生端与结算口径才会看到
        s.setPublished(0);
        s.setPublishedAt(null);
        scoreRepository.save(s);

        // 留痕：只有分数真的变了才记，避免「点一次保存就多一条」""", "ScoreService saveScore 未发布")

s = rep(s, """        return new Dtos.ScoreEntryRow(s.getId(), s.getCourse().getId(), s.getCourse().getCourseName(),
                s.getStudent().getStudentNo(), s.getSemester(), s.getTotalScore(), s.getGradePoint(), s.getIsPass());""",
"""        return new Dtos.ScoreEntryRow(s.getId(), s.getCourse().getId(), s.getCourse().getCourseName(),
                s.getStudent().getStudentNo(), s.getSemester(), s.getTotalScore(), s.getGradePoint(),
                s.getIsPass(), s.getPublished());""", "ScoreService saveScore 返回")

s = rep(s, """        if (scoreRepository.existsByStudent_IdAndCourse_IdAndSemester(student.getId(), course.getId(), semester)) {
            throw new BusinessException(409, "该学生在该学期已有这门课的成绩，请直接修改原记录");
        }""",
"""        String examType = StringUtils.hasText(req.examType()) ? req.examType() : "正考";
        if (scoreRepository.existsByStudent_IdAndCourse_IdAndSemesterAndExamType(
                student.getId(), course.getId(), semester, examType)) {
            throw new BusinessException(409, "该学生在该学期已有这门课的" + examType + "成绩，请直接修改原记录");
        }""", "ScoreService 多轮查重")
s = rep(s, """        s.setExamType(StringUtils.hasText(req.examType()) ? req.examType() : "正考");
        scoreRepository.save(s);""",
"""        s.setExamType(examType);
        s.setPublished(0);
        scoreRepository.save(s);""", "ScoreService 新增未发布")
s = rep(s, """        return new Dtos.ScoreEntryRow(s.getId(), course.getId(), course.getCourseName(),
                student.getStudentNo(), semester, s.getTotalScore(), s.getGradePoint(), s.getIsPass());""",
"""        return new Dtos.ScoreEntryRow(s.getId(), course.getId(), course.getCourseName(),
                student.getStudentNo(), semester, s.getTotalScore(), s.getGradePoint(), s.getIsPass(),
                s.getPublished());""", "ScoreService createScore 返回")

s = rep(s, """    /** 某条成绩的修改记录 */""",
"""    /**
     * 批量发布 / 取消发布：按课程 + 学期，只有教务与管理员可以操作。
     * 未发布期间学生端（我的学籍 / 成绩单）看不到，学分、GPA、预警、毕业预审也不计入。
     */
    @Transactional
    public int publish(Long courseId, String semester, Boolean published) {
        if (!currentUser.isAdminOrAffairs()) {
            throw new BusinessException(403, "只有院系教务或管理员可以发布成绩");
        }
        if (courseId == null || !StringUtils.hasText(semester)) {
            throw new BusinessException("请选择课程与学期");
        }
        int flag = Boolean.TRUE.equals(published) ? 1 : 0;
        return scoreRepository.updatePublished(courseId, semester.trim(), flag);
    }

    /** 某条成绩的修改记录 */""", "ScoreService publish")

s = rep(s, """            if (classId != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("id"), classId));
            }""",
"""            if (classId != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("id"), classId));
            }""", "noop")
s = rep(s, """        List<Dtos.ScoreViewRow> rows = data.getContent().stream()
                .map(s -> new Dtos.ScoreViewRow(s.getId(),
                        s.getStudent().getStudentNo(), s.getStudent().getName(),
                        s.getStudent().getClassInfo() == null ? "" : s.getStudent().getClassInfo().getClassName(),
                        s.getCourse().getCourseNo(), s.getCourse().getCourseName(), s.getSemester(),
                        s.getTotalScore(), s.getGradePoint(), s.getIsPass()))
                .toList();""",
"""        List<Dtos.ScoreViewRow> rows = data.getContent().stream()
                .map(s -> new Dtos.ScoreViewRow(s.getId(),
                        s.getStudent().getStudentNo(), s.getStudent().getName(),
                        s.getStudent().getClassInfo() == null ? "" : s.getStudent().getClassInfo().getClassName(),
                        s.getCourse().getCourseNo(), s.getCourse().getCourseName(), s.getSemester(),
                        s.getTotalScore(), s.getGradePoint(), s.getIsPass(), s.getPublished()))
                .toList();""", "ScoreService page published")
write("service\\ScoreService.java", s)

# ---------- 7. ScoreController：发布接口 ----------
s = read("web\\ScoreController.java")
s = rep(s, """    @GetMapping("/page")""",
"""    @PostMapping("/publish")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "发布 / 取消发布成绩", description = "按课程 + 学期批量操作；发布后学生端才可见")
    public ApiResponse<Integer> publish(@RequestBody Dtos.PublishRequest req) {
        int n = scoreService.publish(req.courseId(), req.semester(), req.published());
        return ApiResponse.ok("已更新 " + n + " 条成绩", n);
    }

    @GetMapping("/page")""", "ScoreController publish")
write("web\\ScoreController.java", s)

# ---------- 8. ImportService：多轮成绩查重 ----------
s = read("service\\ImportService.java")
s = rep(s, """                    Optional<Score> exist = scoreRepository
                            .findByStudent_IdAndCourse_IdAndSemester(student.getId(), course.getId(), semester);""",
"""                    Optional<Score> exist = scoreRepository
                            .findByStudent_IdAndCourse_IdAndSemesterAndExamType(
                                    student.getId(), course.getId(), semester, type);""", "ImportService 多轮")
write("service\\ImportService.java", s)

# ---------- 9. MetaService：课程下拉 ----------
s = read("service\\MetaService.java")
s = rep(s, """    private final ScoreRepository scoreRepository;

    public MetaService(DepartmentRepository deptRepository, MajorRepository majorRepository,
                       ClassInfoRepository classInfoRepository, ScoreRepository scoreRepository) {""",
"""    private final ScoreRepository scoreRepository;
    private final com.yunorange.edu.repository.CourseRepository courseRepository;

    public MetaService(DepartmentRepository deptRepository, MajorRepository majorRepository,
                       ClassInfoRepository classInfoRepository, ScoreRepository scoreRepository,
                       com.yunorange.edu.repository.CourseRepository courseRepository) {""", "MetaService 构造")
s = rep(s, """        this.scoreRepository = scoreRepository;
    }""",
"""        this.scoreRepository = scoreRepository;
        this.courseRepository = courseRepository;
    }""", "MetaService 赋值")
s = rep(s, """        return new Dtos.MetaData(depts, majors, classes,
                List.of("休学", "复学", "转专业", "退学"),
                scoreRepository.findDistinctSemesters());""",
"""        List<Dtos.Option> courses = courseRepository.findAllByOrderByIdAsc().stream()
                .map(c -> new Dtos.Option(c.getId(), c.getCourseName(), null)).toList();

        return new Dtos.MetaData(depts, majors, classes,
                List.of("休学", "复学", "转专业", "退学"),
                scoreRepository.findDistinctSemesters(), courses);""", "MetaService courses")
write("service\\MetaService.java", s)

# ---------- 10. GraduationAuditRepository：按学生取记录 ----------
s = read("repository\\GraduationAuditRepository.java")
s = rep(s, "    long countByResult(String result);",
        "    long countByResult(String result);\n\n    List<GraduationAudit> findByStudent_IdOrderByAuditTimeDesc(Long studentId);",
        "GraduationAuditRepository my")
write("repository\\GraduationAuditRepository.java", s)

# ---------- 11. NotificationService：通用推送方法 ----------
s = read("service\\NotificationService.java")
s = rep(s, """    /* ==================== 内部实现 ==================== */""",
"""    /** 通用推送：给单个账号 */
    @Transactional
    public void notifyUser(Long userId, String type, String title, String content, String refType, Long refId) {
        push(userId, type, title, content, refType, refId);
    }

    /** 通用推送：给全部院系教务 */
    @Transactional
    public void notifyAllAffairs(String type, String title, String content, String refType, Long refId) {
        for (SysUser u : userRepository.findByRoleCode("AFFAIRS")) {
            push(u.getId(), type, title, content, refType, refId);
        }
    }

    /* ==================== 内部实现 ==================== */""", "NotificationService 通用推送")
write("service\\NotificationService.java", s)

# ---------- 12. GraduationService：我的预审 + 申诉 ----------
s = read("service\\GraduationService.java")
s = rep(s, """    private final GraduationAuditRepository auditRepository;
    private final TrainingPlanRepository planRepository;
    private final StudentRepository studentRepository;
    private final CreditService creditService;

    public GraduationService(GraduationAuditRepository auditRepository, TrainingPlanRepository planRepository,
                             StudentRepository studentRepository, CreditService creditService) {
        this.auditRepository = auditRepository;
        this.planRepository = planRepository;
        this.studentRepository = studentRepository;
        this.creditService = creditService;
    }""",
"""    private final GraduationAuditRepository auditRepository;
    private final TrainingPlanRepository planRepository;
    private final StudentRepository studentRepository;
    private final CreditService creditService;
    private final com.yunorange.edu.repository.GraduationAppealRepository appealRepository;
    private final NotificationService notificationService;
    private final CurrentUser currentUser;

    public GraduationService(GraduationAuditRepository auditRepository, TrainingPlanRepository planRepository,
                             StudentRepository studentRepository, CreditService creditService,
                             com.yunorange.edu.repository.GraduationAppealRepository appealRepository,
                             NotificationService notificationService, CurrentUser currentUser) {
        this.auditRepository = auditRepository;
        this.planRepository = planRepository;
        this.studentRepository = studentRepository;
        this.creditService = creditService;
        this.appealRepository = appealRepository;
        this.notificationService = notificationService;
        this.currentUser = currentUser;
    }

    /* ==================== 学生查看预审结果与申诉 ==================== */

    @Transactional(readOnly = true)
    public List<Dtos.GraduationRow> myRows() {
        Student s = currentStudent();
        return auditRepository.findByStudent_IdOrderByAuditTimeDesc(s.getId()).stream().map(this::toRow).toList();
    }

    @Transactional
    public Dtos.GraduationAppealRow submitAppeal(Dtos.GraduationAppealRequest req) {
        Student s = currentStudent();
        if (req == null || req.auditId() == null) {
            throw new BusinessException("请选择要申诉的预审记录");
        }
        if (!StringUtils.hasText(req.reason()) || req.reason().trim().length() < 5) {
            throw new BusinessException("申诉理由至少 5 个字");
        }
        GraduationAudit a = auditRepository.findById(req.auditId())
                .orElseThrow(() -> new BusinessException("预审记录不存在"));
        if (a.getStudent() == null || !a.getStudent().getId().equals(s.getId())) {
            throw new BusinessException(403, "只能对自己的预审结果申诉");
        }
        if ("PASS".equals(a.getResult())) {
            throw new BusinessException("预审已通过，无需申诉");
        }
        if (appealRepository.existsByAuditIdAndStudentIdAndStatusIn(a.getId(), s.getId(), List.of("待处理", "已受理"))) {
            throw new BusinessException(409, "这条预审结果已有处理中的申诉，请等待回复");
        }
        GraduationAppeal ap = new GraduationAppeal();
        ap.setAuditId(a.getId());
        ap.setStudentId(s.getId());
        ap.setReason(req.reason().trim());
        appealRepository.save(ap);
        notificationService.notifyAllAffairs("GRAD_APPEAL", s.getName() + " 对毕业预审结果提出申诉",
                "申诉理由：" + ap.getReason() + "。请在「毕业审核」页处理。", "GRADUATION", ap.getId());
        return toAppealRow(ap);
    }

    @Transactional(readOnly = true)
    public List<Dtos.GraduationAppealRow> myAppeals() {
        Student s = currentStudent();
        return appealRepository.findByStudentIdOrderByCreatedAtDesc(s.getId()).stream()
                .map(this::toAppealRow).toList();
    }

    @Transactional(readOnly = true)
    public PageResult<Dtos.GraduationAppealRow> appealPage(int page, int size, String status) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);
        org.springframework.data.domain.Pageable pageable =
                PageRequest.of(safePage - 1, safeSize, Sort.by(Sort.Direction.DESC, "createdAt"));
        Page<GraduationAppeal> data = StringUtils.hasText(status)
                ? appealRepository.findByStatusOrderByCreatedAtDesc(status, pageable)
                : appealRepository.findAllByOrderByCreatedAtDesc(pageable);
        List<Dtos.GraduationAppealRow> rows = data.getContent().stream().map(this::toAppealRow).toList();
        return PageResult.of(rows, data.getTotalElements(), safePage, safeSize);
    }

    @Transactional
    public void handleAppeal(Long id, Dtos.AppealHandleRequest req, String handler) {
        GraduationAppeal ap = appealRepository.findById(id)
                .orElseThrow(() -> new BusinessException("申诉不存在：" + id));
        if (!"待处理".equals(ap.getStatus())) {
            throw new BusinessException(409, "该申诉已处理，无需重复操作");
        }
        String st = req == null ? null : req.status();
        if (!"已受理".equals(st) && !"已驳回".equals(st)) {
            throw new BusinessException("处理结果只能是「已受理」或「已驳回」");
        }
        if (!StringUtils.hasText(req.reply())) {
            throw new BusinessException("请填写回复内容");
        }
        ap.setStatus(st);
        ap.setReply(req.reply().trim().length() > 480 ? req.reply().trim().substring(0, 480) : req.reply().trim());
        ap.setHandledBy(handler);
        ap.setHandledAt(java.time.LocalDateTime.now());
        appealRepository.save(ap);
        Student s = studentRepository.findById(ap.getStudentId()).orElse(null);
        if (s != null) {
            notificationService.notifyUser(s.getUserId(), "GRAD_APPEAL_RESULT",
                    "你的毕业预审申诉" + st, "院系教务回复：" + ap.getReply(), "GRADUATION", ap.getId());
        }
    }

    private Student currentStudent() {
        return studentRepository.findByUserId(currentUser.id())
                .orElseThrow(() -> new BusinessException("当前账号没有关联学籍档案"));
    }

    private Dtos.GraduationAppealRow toAppealRow(GraduationAppeal ap) {
        Student s = studentRepository.findById(ap.getStudentId()).orElse(null);
        return new Dtos.GraduationAppealRow(ap.getId(), ap.getAuditId(), ap.getStudentId(),
                s == null ? null : s.getStudentNo(), s == null ? null : s.getName(),
                ap.getReason(), ap.getStatus(), ap.getReply(),
                ap.getCreatedAt() == null ? null : TIME_FMT.format(ap.getCreatedAt()),
                ap.getHandledBy(),
                ap.getHandledAt() == null ? null : TIME_FMT.format(ap.getHandledAt()));
    }""", "GraduationService 申诉")
write("service\\GraduationService.java", s)

# ---------- 13. GraduationController：新接口 ----------
s = read("web\\GraduationController.java")
s = rep(s, """    @GetMapping("/page")""",
"""    @GetMapping("/my")
    @PreAuthorize("hasRole('STUDENT')")
    @org.springframework.web.bind.annotation.Operation(summary = "我的毕业预审结果", description = "学生只能看自己的")
    public ApiResponse<java.util.List<Dtos.GraduationRow>> my() {
        return ApiResponse.ok(graduationService.myRows());
    }

    @PostMapping("/appeals")
    @PreAuthorize("hasRole('STUDENT')")
    @Operation(summary = "提交毕业预审申诉")
    public ApiResponse<Dtos.GraduationAppealRow> appeal(@RequestBody Dtos.GraduationAppealRequest req) {
        return ApiResponse.ok("申诉已提交，等待院系教务回复", graduationService.submitAppeal(req));
    }

    @GetMapping("/appeals/my")
    @PreAuthorize("hasRole('STUDENT')")
    @Operation(summary = "我的申诉记录")
    public ApiResponse<java.util.List<Dtos.GraduationAppealRow>> myAppeals() {
        return ApiResponse.ok(graduationService.myAppeals());
    }

    @GetMapping("/appeals/page")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "申诉处理分页")
    public ApiResponse<PageResult<Dtos.GraduationAppealRow>> appealPage(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String status) {
        return ApiResponse.ok(graduationService.appealPage(page, size, status));
    }

    @PostMapping("/appeals/{id}/handle")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "处理申诉", description = "status：已受理 / 已驳回；必须填写回复")
    public ApiResponse<Void> handleAppeal(@PathVariable Long id,
                                         @RequestBody Dtos.AppealHandleRequest req,
                                         org.springframework.security.core.Authentication auth) {
        graduationService.handleAppeal(id, req, auth.getName());
        return ApiResponse.ok("已处理", null);
    }

    @GetMapping("/page")""", "GraduationController 申诉")
s = rep(s, """import io.swagger.v3.oas.annotations.tags.Tag;""",
"""import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;""", "GraduationController import Operation")
s = rep(s, """import com.yunorange.edu.service.GraduationService;""",
"""import com.yunorange.edu.domain.GraduationAppeal;
import com.yunorange.edu.service.GraduationService;""", "GraduationController import entity")
write("web\\GraduationController.java", s)

# ---------- 14. PermissionService：设置权限 ----------
s = read("service\\PermissionService.java")
s = rep(s, """    public static final String LOG_VIEW = "log:view";""",
"""    public static final String LOG_VIEW = "log:view";
    public static final String SETTING_MANAGE = "setting:manage";""", "权限码 SETTING")
s = rep(s, """                    SCORE_VIEW, NOTICE_VIEW, LOG_VIEW),""",
"""                    SCORE_VIEW, NOTICE_VIEW, LOG_VIEW, SETTING_MANAGE),""", "ADMIN setting")
write("service\\PermissionService.java", s)

io.open(r"D:\JavaClass\Final_Project\tools\_patch_batch3_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
