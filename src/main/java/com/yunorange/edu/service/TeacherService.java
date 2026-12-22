package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.domain.*;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.*;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 教师管理服务（对应功能 AUTH-05 / 教师管理）。
 *
 * <p>两类教师共用 teacher 表：任课老师绑定课程，辅导员绑定班级。
 * 新增教师时按「最大工号 + 1」自动生成工号（起始 142800001），
 * 同时创建登录账号（初始密码 123456，首登必须改密）。</p>
 */
@Service
public class TeacherService {

    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");
    private static final String DEFAULT_PASSWORD = "123456";
    private static final long FIRST_TEACHER_NO = 142800001L;

    private final TeacherRepository teacherRepository;
    private final CourseTeacherRepository courseTeacherRepository;
    private final ClassAdvisorRepository classAdvisorRepository;
    private final SysUserRepository userRepository;
    private final CourseRepository courseRepository;
    private final ClassInfoRepository classInfoRepository;
    private final DepartmentRepository departmentRepository;
    private final PasswordEncoder passwordEncoder;
    private final ScopeHelper scopeHelper;
    private final com.yunorange.edu.repository.NotificationRepository notificationRepository;
    private final com.yunorange.edu.repository.StudentRepository studentRepository;
    private final com.yunorange.edu.repository.StudentStatusChangeRepository changeRepository;

    public TeacherService(TeacherRepository teacherRepository,
                          CourseTeacherRepository courseTeacherRepository,
                          ClassAdvisorRepository classAdvisorRepository,
                          SysUserRepository userRepository,
                          CourseRepository courseRepository,
                          ClassInfoRepository classInfoRepository,
                          DepartmentRepository departmentRepository,
                          PasswordEncoder passwordEncoder, ScopeHelper scopeHelper,
                          com.yunorange.edu.repository.NotificationRepository notificationRepository,
                          com.yunorange.edu.repository.StudentStatusChangeRepository changeRepository,
                          com.yunorange.edu.repository.StudentRepository studentRepository) {
        this.teacherRepository = teacherRepository;
        this.courseTeacherRepository = courseTeacherRepository;
        this.classAdvisorRepository = classAdvisorRepository;
        this.userRepository = userRepository;
        this.courseRepository = courseRepository;
        this.classInfoRepository = classInfoRepository;
        this.departmentRepository = departmentRepository;
        this.passwordEncoder = passwordEncoder;
        this.scopeHelper = scopeHelper;
        this.notificationRepository = notificationRepository;
        this.changeRepository = changeRepository;
        this.studentRepository = studentRepository;
    }

    /* ==================== 查询 ==================== */

    @Transactional(readOnly = true)
    public PageResult<Dtos.TeacherRow> page(int page, int size, String keyword, String type) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        final Long deptScope = scopeHelper.deptId();
        Specification<Teacher> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (deptScope != null) {
                ps.add(cb.equal(root.get("deptId"), deptScope));
            }
            if (StringUtils.hasText(keyword)) {
                String like = "%" + keyword.trim() + "%";
                ps.add(cb.or(cb.like(root.get("name"), like), cb.like(root.get("teacherNo"), like)));
            }
            if (StringUtils.hasText(type)) {
                ps.add(cb.equal(root.get("type"), type));
            }
            return cb.and(ps.toArray(new Predicate[0]));
        };

        Page<Teacher> data = teacherRepository.findAll(spec,
                PageRequest.of(safePage - 1, safeSize, Sort.by("teacherNo")));

        Map<Long, String> courseNames = courseRepository.findAllByOrderByIdAsc().stream()
                .collect(Collectors.toMap(Course::getId, Course::getCourseName));
        Map<Long, String> classNames = classInfoRepository.findAllWithMajor().stream()
                .collect(Collectors.toMap(ClassInfo::getId, ClassInfo::getClassName));
        Map<Long, String> depts = departmentRepository.findAllByOrderByIdAsc().stream()
                .collect(Collectors.toMap(Department::getId, Department::getDeptName));

        List<Dtos.TeacherRow> rows = data.getContent().stream()
                .map(t -> toRow(t, courseNames, classNames, depts))
                .toList();
        return PageResult.of(rows, data.getTotalElements(), safePage, safeSize);
    }

    /* ==================== 新增 / 启停用 / 重置密码 ==================== */

    @Transactional
    public Dtos.TeacherRow create(Dtos.TeacherSave req) {
        if (!StringUtils.hasText(req.name())) {
            throw new BusinessException("请输入教师姓名");
        }
        String type = req.type();
        if (!"COURSE".equals(type) && !"COUNSELOR".equals(type)) {
            throw new BusinessException("教师类型只能是 COURSE（任课老师）或 COUNSELOR（辅导员）");
        }

        Teacher t = new Teacher();
        t.setTeacherNo(nextTeacherNo());
        t.setName(req.name().trim());
        t.setGender(StringUtils.hasText(req.gender()) ? req.gender() : "男");
        t.setType(type);
        t.setTitle(StringUtils.hasText(req.title()) ? req.title() : "讲师");
        t.setDeptId(req.deptId());
        t.setPhone(req.phone());
        t.setStatus(1);
        teacherRepository.save(t);

        SysUser user = new SysUser();
        user.setUsername(t.getTeacherNo());
        user.setPassword(passwordEncoder.encode(DEFAULT_PASSWORD));
        user.setRealName(t.getName());
        user.setRoleCode("COURSE".equals(type) ? "TEACHER" : "COUNSELOR");
        user.setMustChangePassword(1);
        user.setTeacherId(t.getId());
        user.setStatus(1);
        // 账号所属院系跟随教师档案
        user.setDeptId(t.getDeptId());
        userRepository.save(user);

        return toRow(t, Map.of(), Map.of(), Map.of());
    }

    /** 工号顺延：起始 142800001，之后取当前最大值 +1 */
    private String nextTeacherNo() {
        String max = teacherRepository.findMaxTeacherNo();
        long next = FIRST_TEACHER_NO;
        if (StringUtils.hasText(max)) {
            try {
                next = Long.parseLong(max) + 1;
            } catch (NumberFormatException ignored) {
                next = FIRST_TEACHER_NO;
            }
        }
        while (teacherRepository.existsByTeacherNo(String.valueOf(next))) {
            next++;
        }
        return String.valueOf(next);
    }

    @Transactional
    public void toggleStatus(Long id) {
        Teacher t = get(id);
        t.setStatus(t.getStatus() != null && t.getStatus() == 1 ? 0 : 1);
        teacherRepository.save(t);
        userRepository.findByTeacherId(id).ifPresent(u -> {
            u.setStatus(t.getStatus());
            userRepository.save(u);
        });
    }

    /**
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
        // 审批记录里存的是登录账号（工号），历史数据也可能存姓名，两种都查
        if (changeRepository.existsByTeacherAuditor(t.getTeacherNo()) || changeRepository.existsByTeacherAuditor(t.getName())
                || changeRepository.existsByAuditBy(t.getTeacherNo()) || changeRepository.existsByAuditBy(t.getName())) {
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
    public void resetPassword(Long id) {
        SysUser user = userRepository.findByTeacherId(id)
                .orElseThrow(() -> new BusinessException("该教师没有登录账号"));
        user.setPassword(passwordEncoder.encode(DEFAULT_PASSWORD));
        user.setMustChangePassword(1);
        user.setFailCount(0);
        user.setLockUntil(null);
        userRepository.save(user);
    }

    /* ==================== 供其他服务使用 ==================== */

    @Transactional(readOnly = true)
    public Teacher get(Long id) {
        return teacherRepository.findById(id)
                .orElseThrow(() -> new BusinessException("教师不存在：" + id));
    }

    /** 辅导员所带班级 id 列表（数据范围控制） */
    @Transactional(readOnly = true)
    public List<Long> classIdsOfTeacher(Long teacherId) {
        return classAdvisorRepository.findByTeacherId(teacherId).stream()
                .map(ClassAdvisor::getClassId).toList();
    }

    /** 任课老师所教课程 id 列表 */
    @Transactional(readOnly = true)
    public List<Long> courseIdsOfTeacher(Long teacherId) {
        return courseTeacherRepository.findByTeacherId(teacherId).stream()
                .map(CourseTeacher::getCourseId).toList();
    }

    /** 某班级的辅导员账号 id（发通知用） */
    @Transactional(readOnly = true)
    public Long counselorUserIdOfClass(Long classId) {
        return classAdvisorRepository.findByClassId(classId)
                .flatMap(ca -> userRepository.findByTeacherId(ca.getTeacherId()))
                .map(SysUser::getId)
                .orElse(null);
    }

    /** 某班级的辅导员姓名 */
    @Transactional(readOnly = true)
    public String counselorNameOfClass(Long classId) {
        return classAdvisorRepository.findByClassId(classId)
                .flatMap(ca -> teacherRepository.findById(ca.getTeacherId()))
                .map(Teacher::getName)
                .orElse("—");
    }

    /* ==================== 辅导员管理班级（院系教务/管理员在教师管理中指定） ==================== */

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
        java.util.Set<Long> depts = new java.util.HashSet<>();
        for (Long classId : keep) {
            com.yunorange.edu.domain.ClassInfo ci = classInfoRepository.findById(classId)
                    .orElseThrow(() -> new BusinessException(404, "班级不存在：" + classId));
            if (ci.getMajor() != null && ci.getMajor().getDept() != null) {
                depts.add(ci.getMajor().getDept().getId());
            }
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
        // 辅导员只带一个院系的班级时，院系跟随班级（跨院系带班则不强行指定）
        if (depts.size() == 1) {
            Long deptId = depts.iterator().next();
            t.setDeptId(deptId);
            teacherRepository.save(t);
            if (account != null) {
                account.setDeptId(deptId);
                userRepository.save(account);
            }
        }
    }

    private Dtos.TeacherRow toRow(Teacher t, Map<Long, String> courseNames,
                                  Map<Long, String> classNames, Map<Long, String> depts) {
        List<String> courses = courseTeacherRepository.findByTeacherId(t.getId()).stream()
                .map(ct -> courseNames.getOrDefault(ct.getCourseId(), "课程" + ct.getCourseId()))
                .toList();
        List<String> classes = classAdvisorRepository.findByTeacherId(t.getId()).stream()
                .map(ca -> classNames.getOrDefault(ca.getClassId(), "班级" + ca.getClassId()))
                .toList();
        return new Dtos.TeacherRow(t.getId(), t.getTeacherNo(), t.getName(), t.getGender(), t.getType(),
                "COURSE".equals(t.getType()) ? "任课老师" : "辅导员",
                t.getTitle(), t.getDeptId() == null ? null : depts.get(t.getDeptId()), t.getPhone(),
                t.getStatus(), t.getCreatedAt() == null ? null : TIME_FMT.format(t.getCreatedAt()),
                courses, classes);
    }
}
