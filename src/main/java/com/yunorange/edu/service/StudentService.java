package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.domain.ClassInfo;
import com.yunorange.edu.domain.Student;
import com.yunorange.edu.domain.StudentStatusChange;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.ClassInfoRepository;
import com.yunorange.edu.repository.StudentRepository;
import com.yunorange.edu.repository.StudentStatusChangeRepository;
import jakarta.persistence.criteria.Predicate;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.stream.Collectors;

/**
 * 学籍管理服务（对应功能明细 STU-01 ～ STU-03）。
 *
 * <p>这里的两个教学点：</p>
 * <ol>
 *   <li><b>分页 + 条件查询</b>：用 Specification 动态拼 where，条件为空就跳过，
 *       一个方法支持「关键字/班级/专业/学籍状态」任意组合；</li>
 *   <li><b>避免 N+1</b>：班级、专业、院系先用一条 join fetch 查成 Map，
 *       再在内存里组装 DTO，120 条学生记录也只发 2 条 SQL。</li>
 * </ol>
 */
@Service
public class StudentService {

    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");

    private final StudentRepository studentRepository;
    private final ClassInfoRepository classInfoRepository;
    private final StudentStatusChangeRepository changeRepository;
    private final CreditService creditService;
    private final com.yunorange.edu.repository.SysUserRepository userRepository;
    private final com.yunorange.edu.repository.ScoreRepository scoreRepository;
    private final com.yunorange.edu.repository.GraduationAuditRepository auditRepository;
    private final com.yunorange.edu.repository.WarningRecordRepository warningRepository;
    private final CurrentUser currentUser;
    private final TeacherService teacherService;
    private final org.springframework.security.crypto.password.PasswordEncoder passwordEncoder;
    private final ScopeHelper scopeHelper;
    private final com.yunorange.edu.repository.StudentArchiveRepository archiveRepository;
    private final FileStorageService fileStorage;
    private final com.yunorange.edu.repository.NotificationRepository notificationRepository;

    public StudentService(StudentRepository studentRepository, ClassInfoRepository classInfoRepository,
                          StudentStatusChangeRepository changeRepository, CreditService creditService,
                          com.yunorange.edu.repository.SysUserRepository userRepository,
                          com.yunorange.edu.repository.ScoreRepository scoreRepository,
                          com.yunorange.edu.repository.GraduationAuditRepository auditRepository,
                          com.yunorange.edu.repository.WarningRecordRepository warningRepository,
                          CurrentUser currentUser,
                          TeacherService teacherService,
                          org.springframework.security.crypto.password.PasswordEncoder passwordEncoder,
                          ScopeHelper scopeHelper,
                          com.yunorange.edu.repository.StudentArchiveRepository archiveRepository,
                          FileStorageService fileStorage,
                          com.yunorange.edu.repository.NotificationRepository notificationRepository) {
        this.studentRepository = studentRepository;
        this.classInfoRepository = classInfoRepository;
        this.changeRepository = changeRepository;
        this.creditService = creditService;
        this.userRepository = userRepository;
        this.scoreRepository = scoreRepository;
        this.auditRepository = auditRepository;
        this.warningRepository = warningRepository;
        this.currentUser = currentUser;
        this.teacherService = teacherService;
        this.passwordEncoder = passwordEncoder;
        this.scopeHelper = scopeHelper;
        this.archiveRepository = archiveRepository;
        this.fileStorage = fileStorage;
        this.notificationRepository = notificationRepository;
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
        Long scopedDept = scopeHelper.deptId();
        if (scopedDept != null) {
            Long deptId = s.getClassInfo() == null || s.getClassInfo().getMajor() == null
                    || s.getClassInfo().getMajor().getDept() == null ? null
                    : s.getClassInfo().getMajor().getDept().getId();
            if (!scopedDept.equals(deptId)) {
                throw new BusinessException(403, "只能查看本院学生的档案");
            }
        }
    }

    /* ==================== 查询 ==================== */

    @Transactional(readOnly = true)
    public PageResult<Dtos.StudentRow> page(int page, int size, String keyword,
                                            Long classId, Long majorId, String status) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        List<Long> scopeClasses = scopeClassIds();
        if (scopeClasses != null && scopeClasses.isEmpty()) {
            return PageResult.of(List.of(), 0, safePage, safeSize);
        }
        Page<Student> pageData = studentRepository.findAll(
                buildSpec(keyword, classId, majorId, status, scopeClasses, scopeStudentId()),
                PageRequest.of(safePage - 1, safeSize, Sort.by("studentNo")));

        Map<Long, ClassInfo> classMap = classInfoRepository.findAllWithMajor().stream()
                .collect(Collectors.toMap(ClassInfo::getId, c -> c));

        List<Dtos.StudentRow> rows = pageData.getContent().stream()
                .map(s -> toRow(s, classMap.get(s.getClassInfo().getId())))
                .toList();

        return PageResult.of(rows, pageData.getTotalElements(), safePage, safeSize);
    }

    /**
     * 导出用：返回「当前筛选条件下的全部记录」，不分页。
     * 与列表共用同一个 Specification，保证导出内容和页面上看到的一致。
     */
    @Transactional(readOnly = true)
    public List<Dtos.StudentRow> listAll(String keyword, Long classId, Long majorId, String status) {
        List<Student> students = studentRepository.findAll(
                buildSpec(keyword, classId, majorId, status, scopeClassIds(), scopeStudentId()),
                Sort.by("studentNo"));
        Map<Long, ClassInfo> classMap = classInfoRepository.findAllWithMajor().stream()
                .collect(Collectors.toMap(ClassInfo::getId, c -> c));
        return students.stream().map(s -> toRow(s, classMap.get(s.getClassInfo().getId()))).toList();
    }

    /** 分页与导出共用的查询条件 */
    private Specification<Student> buildSpec(String keyword, Long classId, Long majorId, String status,
                                             List<Long> scopeClasses, Long scopeStudent) {
        return (root, query, cb) -> {
            List<Predicate> predicates = new ArrayList<>();
            if (StringUtils.hasText(keyword)) {
                String like = "%" + keyword.trim() + "%";
                predicates.add(cb.or(
                        cb.like(root.get("name"), like),
                        cb.like(root.get("studentNo"), like)));
            }
            if (classId != null) {
                predicates.add(cb.equal(root.get("classInfo").get("id"), classId));
            }
            if (majorId != null) {
                predicates.add(cb.equal(root.get("classInfo").get("major").get("id"), majorId));
            }
            if (StringUtils.hasText(status)) {
                predicates.add(cb.equal(root.get("status"), status));
            }
            if (scopeClasses != null) {
                predicates.add(root.get("classInfo").get("id").in(scopeClasses));
            }
            if (scopeStudent != null) {
                predicates.add(cb.equal(root.get("id"), scopeStudent));
            }
            Long scopedDept = scopeHelper.deptId();
            if (scopedDept != null) {
                predicates.add(cb.equal(root.get("classInfo").get("major").get("dept").get("id"), scopedDept));
            }
            return cb.and(predicates.toArray(new Predicate[0]));
        };
    }

    /** 学籍详情：基本信息 + 异动历史 + 学分进度，三个区域一次返回（对应页面 UI-04） */
    @Transactional(readOnly = true)
    public Dtos.StudentDetail detail(Long id) {
        Student student = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        checkReadable(student);
        ClassInfo clazz = classInfoRepository.findAllWithMajor().stream()
                .filter(c -> c.getId().equals(student.getClassInfo().getId()))
                .findFirst()
                .orElseThrow(() -> new BusinessException("班级数据异常"));

        Dtos.StudentRow base = toRow(student, clazz);
        List<Dtos.StatusChangeRow> changes = changeRepository.findByStudentIdWithStudent(id).stream()
                .map(this::toChangeRow)
                .toList();
        Dtos.CreditSummary credit = creditService.summary(id);
        List<Dtos.StudentArchiveRow> archives = archiveRepository.findByStudentIdOrderByArchivedAtDesc(id)
                .stream().map(this::toArchiveRow).toList();
        return new Dtos.StudentDetail(base, changes, credit, archives);
    }

    /**
     * 「我的学籍」：根据当前登录账号反查自己的档案。
     * <p>这是数据级权限的演示——学生角色不传任何 id，服务端只认令牌里的身份，
     * 因此无论前端怎么改请求参数，都只能看到自己。</p>
     */
    @Transactional(readOnly = true)
    public Dtos.StudentDetail detailByUsername(String username) {
        Long userId = userRepository.findByUsername(username)
                .orElseThrow(() -> new BusinessException(401, "登录状态已失效"))
                .getId();
        Student self = studentRepository.findByUserId(userId)
                .orElseThrow(() -> new BusinessException(403, "当前账号未绑定学籍档案（请用学生账号登录）"));
        return detail(self.getId());
    }

    /* ==================== 增删改 ==================== */
    @Transactional
    public Dtos.StudentRow create(Dtos.StudentSaveRequest req) {
        validate(req);
        if (studentRepository.findByStudentNo(req.studentNo().trim()).isPresent()) {
            throw new BusinessException(409, "学号已存在：" + req.studentNo());
        }
        Student s = new Student();
        apply(s, req);
        ClassInfo clazz = classInfoRepository.findById(req.classId()).orElseThrow();
        openAccount(s);
        studentRepository.save(s);
        return toRow(s, clazz);
    }

    /** 新建学籍时同步开一个登录账号：账号=学号，初始密码 123456，首次登录必须改密完成注册 */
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
        // 账号所属院系 = 学籍所在班级的专业院系
        if (s.getClassInfo() != null && s.getClassInfo().getMajor() != null
                && s.getClassInfo().getMajor().getDept() != null) {
            u.setDeptId(s.getClassInfo().getMajor().getDept().getId());
        }
        userRepository.save(u);
        s.setUserId(u.getId());
    }

    @Transactional
    public Dtos.StudentRow update(Long id, Dtos.StudentSaveRequest req) {
        validate(req);
        Student s = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        if (s.getArchived() != null && s.getArchived() == 1) {
            throw new BusinessException(409, "该学生已归档，学籍为只读，不能修改");
        }
        // 学号唯一性校验要排除自己，否则「不改学号直接保存」也会报冲突
        studentRepository.findByStudentNo(req.studentNo().trim())
                .filter(other -> !other.getId().equals(id))
                .ifPresent(other -> {
                    throw new BusinessException(409, "学号已被占用：" + req.studentNo());
                });
        apply(s, req);
        studentRepository.save(s);
        // 学籍换了班级（甚至换了院系）时，登录账号的所属院系跟着更新
        if (s.getUserId() != null && s.getClassInfo() != null && s.getClassInfo().getMajor() != null
                && s.getClassInfo().getMajor().getDept() != null) {
            final Long deptId = s.getClassInfo().getMajor().getDept().getId();
            userRepository.findById(s.getUserId()).ifPresent(u -> {
                if (u.getDeptId() == null || !u.getDeptId().equals(deptId)) {
                    u.setDeptId(deptId);
                    userRepository.save(u);
                }
            });
        }
        return toRow(s, classInfoRepository.findById(req.classId()).orElseThrow());
    }

    @Transactional
    public void delete(Long id) {
        Student s = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));

        // 删除前先显式统计引用：外键报错被包装后只会变成 500，提示也不明确。
        // 这里主动拦成 409，既符合「业务冲突」的语义，也能告诉前端到底是什么挡住了删除。
        long refs = scoreRepository.countByStudent_Id(id)
                + changeRepository.countByStudent_Id(id)
                + auditRepository.countByStudent_Id(id)
                + warningRepository.countByStudent_Id(id);
        if (refs > 0) {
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
    }

    /* ==================== 内部方法 ==================== */

    private void validate(Dtos.StudentSaveRequest req) {
        if (!StringUtils.hasText(req.studentNo())) {
            throw new BusinessException("学号不能为空");
        }
        if (!StringUtils.hasText(req.name())) {
            throw new BusinessException("姓名不能为空");
        }
        if (req.classId() == null) {
            throw new BusinessException("请选择班级");
        }
        if (req.gender() == null || !List.of("男", "女").contains(req.gender())) {
            throw new BusinessException("性别只能为男或女");
        }
        if (StringUtils.hasText(req.idCard()) && !req.idCard().trim().matches("\\d{17}[\\dXx]")) {
            throw new BusinessException("身份证号格式不正确（18 位）");
        }
    }

    private void apply(Student s, Dtos.StudentSaveRequest req) {
        ClassInfo clazz = classInfoRepository.findById(req.classId())
                .orElseThrow(() -> new BusinessException("班级不存在：" + req.classId()));
        s.setStudentNo(req.studentNo().trim());
        s.setName(req.name().trim());
        s.setGender(req.gender());
        s.setClassInfo(clazz);
        s.setEnrollYear(req.enrollYear() == null ? clazz.getGrade() : req.enrollYear());
        s.setStatus(StringUtils.hasText(req.status()) ? req.status() : "在读");
        s.setIdCard(req.idCard());
        s.setAddress(req.address());
        s.setGuardianName(req.guardianName());
        s.setGuardianPhone(req.guardianPhone());
        s.setPhone(req.phone());
        s.setEmail(req.email());
    }

    private Dtos.StudentRow toRow(Student s, ClassInfo clazz) {
        String className = clazz == null ? "" : clazz.getClassName();
        String majorName = clazz == null ? "" : clazz.getMajor().getMajorName();
        String deptName = clazz == null ? "" : clazz.getMajor().getDept().getDeptName();
        Long classId = clazz == null ? null : clazz.getId();
        // 脱敏：管理员与学生本人看明文；辅导员与教务看脱敏值
        String role = currentUser.role();
        // 管理员/教务需要维护档案，看明文；本人看自己的明文；辅导员只读，看脱敏值
        boolean full = "ADMIN".equals(role) || "AFFAIRS".equals(role) || ("STUDENT".equals(role) && isSelf(s));
        String idCard = full ? s.getIdCard() : maskIdCard(s.getIdCard());
        String phone = full ? s.getPhone() : maskPhone(s.getPhone());
        String email = full ? s.getEmail() : maskEmail(s.getEmail());
        String address = full ? s.getAddress() : maskAddress(s.getAddress());
        String guardianPhone = full ? s.getGuardianPhone() : maskPhone(s.getGuardianPhone());
        String photoUrl = StringUtils.hasText(s.getPhotoPath()) ? "/api/students/" + s.getId() + "/photo" : null;
        // 只有没有任何业务记录、且未归档的学生才能删除；前端据此决定是否显示删除按钮
        long refs = scoreRepository.countByStudent_Id(s.getId())
                + changeRepository.countByStudent_Id(s.getId())
                + auditRepository.countByStudent_Id(s.getId())
                + warningRepository.countByStudent_Id(s.getId());
        boolean deletable = refs == 0 && (s.getArchived() == null || s.getArchived() == 0);
        return new Dtos.StudentRow(s.getId(), s.getStudentNo(), s.getName(), s.getGender(), classId,
                className, majorName, deptName, s.getEnrollYear(), s.getStatus(), phone, email,
                idCard, address, s.getGuardianName(), guardianPhone, photoUrl,
                s.getArchived() == null ? 0 : s.getArchived(), deletable);
    }

    private boolean isSelf(Student s) {
        Long own = studentRepository.findByUserId(currentUser.id()).map(Student::getId).orElse(null);
        return own != null && own.equals(s.getId());
    }

    private static String maskIdCard(String v) {
        if (!StringUtils.hasText(v)) return v;
        if (v.length() <= 7) return "****";
        return v.substring(0, 3) + "***********" + v.substring(v.length() - 4);
    }

    private static String maskPhone(String v) {
        if (!StringUtils.hasText(v)) return v;
        if (v.length() < 7) return "****";
        return v.substring(0, 3) + "****" + v.substring(v.length() - 4);
    }

    private static String maskEmail(String v) {
        if (!StringUtils.hasText(v)) return v;
        int at = v.indexOf('@');
        if (at <= 1) return "***" + (at >= 0 ? v.substring(at) : "");
        return v.substring(0, 2) + "***" + v.substring(at);
    }

    private static String maskAddress(String v) {
        if (!StringUtils.hasText(v)) return v;
        return v.length() <= 6 ? v.substring(0, Math.min(2, v.length())) + "***" : v.substring(0, 6) + "****";
    }

    private Dtos.StudentArchiveRow toArchiveRow(com.yunorange.edu.domain.StudentArchive a) {
        return new Dtos.StudentArchiveRow(a.getId(), a.getArchiveType(), a.getReason(), a.getArchivedBy(),
                a.getArchivedAt() == null ? null : TIME_FMT.format(a.getArchivedAt()));
    }

    /** 毕业 / 退学归档：写入归档记录并把学籍置为只读 */
    @Transactional
    public Dtos.StudentArchiveRow archive(Long id, Dtos.StudentArchiveRequest req) {
        Student s = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        if (s.getArchived() != null && s.getArchived() == 1) {
            throw new BusinessException(409, "该学生已归档，不可重复办理");
        }
        String type = req == null ? null : req.archiveType();
        if (!"毕业".equals(type) && !"退学".equals(type)) {
            throw new BusinessException("归档类型只能是「毕业」或「退学」");
        }
        if ("毕业".equals(type)) {
            boolean pass = auditRepository.findByStudent_IdOrderByAuditTimeDesc(id).stream()
                    .anyMatch(a -> "PASS".equals(a.getResult()));
            if (!pass) {
                throw new BusinessException(409, "该学生尚未通过毕业预审，不能办理毕业归档");
            }
        }
        if ("退学".equals(type) && !"退学".equals(s.getStatus())) {
            throw new BusinessException(409, "该学生当前学籍状态不是「退学」，请先通过异动审批办理退学");
        }
        s.setStatus(type);
        s.setArchived(1);
        s.setArchivedAt(java.time.LocalDateTime.now());
        studentRepository.save(s);
        com.yunorange.edu.domain.StudentArchive a = new com.yunorange.edu.domain.StudentArchive();
        a.setStudentId(id);
        a.setArchiveType(type);
        a.setReason(StringUtils.hasText(req.reason()) ? req.reason().trim() : type + "归档");
        a.setArchivedBy(currentUser.get().getRealName());
        archiveRepository.save(a);
        return toArchiveRow(a);
    }

    @Transactional(readOnly = true)
    public List<Dtos.StudentArchiveRow> archives(Long id) {
        return archiveRepository.findByStudentIdOrderByArchivedAtDesc(id).stream().map(this::toArchiveRow).toList();
    }

    /** 上传学生照片（jpg/png，≤2MB） */
    @Transactional
    public void uploadPhoto(Long id, org.springframework.web.multipart.MultipartFile file) {
        Student s = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        if (s.getArchived() != null && s.getArchived() == 1) {
            throw new BusinessException(409, "已归档学生不可修改");
        }
        String relative = fileStorage.store(file, "photos", List.of("jpg", "jpeg", "png"), 2L * 1024 * 1024);
        String old = s.getPhotoPath();
        s.setPhotoPath(relative);
        studentRepository.save(s);
        if (StringUtils.hasText(old) && !old.equals(relative)) {
            fileStorage.delete(old);
        }
    }

    @Transactional(readOnly = true)
    public Dtos.PhotoFile photo(Long id) {
        Student s = studentRepository.findById(id)
                .orElseThrow(() -> new BusinessException("学生不存在：" + id));
        checkReadable(s);
        if (!StringUtils.hasText(s.getPhotoPath())) {
            throw new BusinessException(404, "该学生未上传照片");
        }
        String type = s.getPhotoPath().toLowerCase().endsWith(".png") ? "image/png" : "image/jpeg";
        return new Dtos.PhotoFile(type, fileStorage.read(s.getPhotoPath()));
    }

    private Dtos.StatusChangeRow toChangeRow(StudentStatusChange c) {
        Student st = c.getStudent();
        return new Dtos.StatusChangeRow(c.getId(), st.getId(), st.getStudentNo(), st.getName(),
                st.getClassInfo() == null ? "" : st.getClassInfo().getClassName(),
                c.getChangeType(), c.getReason(), c.getStatus(),
                c.getApplyTime() == null ? null : TIME_FMT.format(c.getApplyTime()),
                c.getTeacherAuditor(), c.getTeacherOpinion(),
                c.getTeacherAuditTime() == null ? null : TIME_FMT.format(c.getTeacherAuditTime()),
                c.getAuditBy(), c.getAuditOpinion(),
                c.getAuditTime() == null ? null : TIME_FMT.format(c.getAuditTime()),
                c.getArchiveTime() == null ? null : TIME_FMT.format(c.getArchiveTime()),
                c.getVersion());
    }
}
