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
                          com.yunorange.edu.repository.StudentStatusChangeRepository changeRepository) {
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
