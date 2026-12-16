package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.domain.SysUser;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.SysUserRepository;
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

/**
 * 用户与角色管理（对应功能 AUTH-03）。
 *
 * <p>管理员可以：分页查询账号、修改角色、启用/禁用、重置密码、解除锁定。
 * 出于安全考虑，接口永远不返回密码字段；重置密码统一回到初始密码 123456，
 * 由用户首次登录后自行修改（修改密码接口后续版本补充）。</p>
 */
@Service
public class UserService {

    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");
    private static final List<String> ROLES = List.of("ADMIN", "AFFAIRS", "TEACHER", "STUDENT");
    private static final String DEFAULT_PASSWORD = "123456";

    private final SysUserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final PermissionService permissionService;
    private final com.yunorange.edu.repository.DepartmentRepository departmentRepository;
    private final com.yunorange.edu.repository.StudentRepository studentRepository;
    private final CurrentUser currentUser;
    private final com.yunorange.edu.repository.ClassAdvisorRepository advisorRepository;
    private final com.yunorange.edu.repository.ClassInfoRepository classInfoRepository;
    private final com.yunorange.edu.repository.TeacherRepository teacherRepository;

    public UserService(SysUserRepository userRepository, PasswordEncoder passwordEncoder,
                       PermissionService permissionService,
                       com.yunorange.edu.repository.DepartmentRepository departmentRepository,
                       com.yunorange.edu.repository.StudentRepository studentRepository,
                       CurrentUser currentUser,
                       com.yunorange.edu.repository.ClassAdvisorRepository advisorRepository,
                       com.yunorange.edu.repository.ClassInfoRepository classInfoRepository,
                       com.yunorange.edu.repository.TeacherRepository teacherRepository) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.permissionService = permissionService;
        this.departmentRepository = departmentRepository;
        this.studentRepository = studentRepository;
        this.currentUser = currentUser;
        this.advisorRepository = advisorRepository;
        this.classInfoRepository = classInfoRepository;
        this.teacherRepository = teacherRepository;
    }

    @Transactional(readOnly = true)
    public PageResult<Dtos.UserRow> page(int page, int size, String keyword, String roleCode) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        Specification<SysUser> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (StringUtils.hasText(keyword)) {
                String like = "%" + keyword.trim() + "%";
                ps.add(cb.or(cb.like(root.get("username"), like), cb.like(root.get("realName"), like)));
            }
            if (StringUtils.hasText(roleCode)) {
                ps.add(cb.equal(root.get("roleCode"), roleCode));
            }
            return cb.and(ps.toArray(new Predicate[0]));
        };

        Page<SysUser> data = userRepository.findAll(spec,
                PageRequest.of(safePage - 1, safeSize, Sort.by("id")));
        List<Dtos.UserRow> rows = data.getContent().stream().map(this::toRow).toList();
        return PageResult.of(rows, data.getTotalElements(), safePage, safeSize);
    }

    /** 修改角色或启停用 */
    @Transactional
    public Dtos.UserRow update(Long id, Dtos.UserUpdate req) {
        SysUser user = get(id);
        if (StringUtils.hasText(req.roleCode())) {
            if (!permissionService.roleCodes().contains(req.roleCode())) {
                throw new BusinessException("角色不存在：" + req.roleCode());
            }
            user.setRoleCode(req.roleCode());
            // 角色改成非辅导员时，解除该账号（教师档案）的班级分配，避免班级挂在已不当辅导员的人名下
            if (!"COUNSELOR".equals(user.getRoleCode()) && user.getTeacherId() != null) {
                for (com.yunorange.edu.domain.ClassAdvisor ca : advisorRepository.findByTeacherId(user.getTeacherId())) {
                    advisorRepository.delete(ca);
                }
                advisorRepository.flush();
            }
        }
        if (req.deptId() != null) {
            user.setDeptId(req.deptId() == 0 ? null : req.deptId());
        }
        if (req.status() != null) {
            if (req.status() != 0 && req.status() != 1) {
                throw new BusinessException("状态只能是 1（启用）或 0（禁用）");
            }
            // 不允许把自己禁用，避免把自己锁在系统外
            if (user.getUsername().equals("admin") && req.status() == 0) {
                throw new BusinessException(409, "不能禁用内置管理员账号");
            }
            user.setStatus(req.status());
        }
        userRepository.save(user);
        return toRow(user);
    }

    /** 新增用户账号（不属于学生/教师的独立管理类账号） */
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

    /** 重置为初始密码（BCrypt 存储） */
    @Transactional
    public void resetPassword(Long id) {
        SysUser user = get(id);
        user.setPassword(passwordEncoder.encode(DEFAULT_PASSWORD));
        user.setFailCount(0);
        user.setLockUntil(null);
        userRepository.save(user);
    }

    /** 解除锁定（清失败计数与锁定时间） */
    @Transactional
    public void unlock(Long id) {
        SysUser user = get(id);
        user.setFailCount(0);
        user.setLockUntil(null);
        userRepository.save(user);
    }

    /* ==================== 辅导员管理班级 ==================== */

    /** 全部班级 + 当前账号是否管理（管理员分配班级用） */
    @Transactional(readOnly = true)
    public List<Dtos.CounselorClassRow> counselorClasses(Long userId) {
        SysUser u = get(userId);
        requireCounselor(u);
        List<Long> managed = advisorRepository.findByTeacherId(u.getTeacherId()).stream()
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

    /** 保存辅导员管理的班级：一个班级只保留一位辅导员，未勾选的班级解除本账号的管理 */
    @Transactional
    public void assignClasses(Long userId, Dtos.ClassAssignRequest req) {
        SysUser u = get(userId);
        requireCounselor(u);
        Long teacherId = u.getTeacherId();
        List<Long> keep = req == null || req.classIds() == null ? List.of()
                : req.classIds().stream().filter(java.util.Objects::nonNull).distinct().toList();
        for (com.yunorange.edu.domain.ClassAdvisor ca : advisorRepository.findByTeacherId(teacherId)) {
            if (!keep.contains(ca.getClassId())) {
                advisorRepository.delete(ca);
            }
        }
        advisorRepository.flush();
        java.util.Set<Long> depts = new java.util.HashSet<>();
        for (Long classId : keep) {
            com.yunorange.edu.domain.ClassInfo ci = classInfoRepository.findById(classId)
                    .orElseThrow(() -> new BusinessException(404, "班级不存在：" + classId));
            if (ci.getMajor() != null && ci.getMajor().getDept() != null) {
                depts.add(ci.getMajor().getDept().getId());
            }
            com.yunorange.edu.domain.ClassAdvisor existing = advisorRepository.findByClassId(ci.getId()).orElse(null);
            if (existing == null) {
                com.yunorange.edu.domain.ClassAdvisor ca = new com.yunorange.edu.domain.ClassAdvisor();
                ca.setClassId(ci.getId());
                ca.setTeacherId(teacherId);
                advisorRepository.save(ca);
            } else if (!teacherId.equals(existing.getTeacherId())) {
                existing.setTeacherId(teacherId);
                advisorRepository.save(existing);
            }
        }
        advisorRepository.flush();
        // 辅导员只带一个院系的班级时，登录账号与教师档案的院系跟随班级
        if (depts.size() == 1) {
            Long deptId = depts.iterator().next();
            u.setDeptId(deptId);
            userRepository.save(u);
            teacherRepository.findById(teacherId).ifPresent(t -> {
                t.setDeptId(deptId);
                teacherRepository.save(t);
            });
        }
    }

    private void requireCounselor(SysUser u) {
        if (!"COUNSELOR".equals(u.getRoleCode())) {
            throw new BusinessException(409, "只有角色为辅导员的账号才能分配管理班级");
        }
        if (u.getTeacherId() == null) {
            throw new BusinessException(409, "该账号没有关联教师档案，无法分配班级；请先在「教师管理」中创建辅导员");
        }
    }

    private SysUser get(Long id) {
        return userRepository.findById(id)
                .orElseThrow(() -> new BusinessException("账号不存在：" + id));
    }

    private Dtos.UserRow toRow(SysUser u) {
        String deptName = null;
        if (u.getDeptId() != null) {
            deptName = departmentRepository.findById(u.getDeptId())
                    .map(d -> d.getDeptName()).orElse(null);
        }
        return new Dtos.UserRow(u.getId(), u.getUsername(), u.getRealName(), u.getRoleCode(),
                permissionService.roleName(u.getRoleCode()), u.getStatus(), u.getFailCount(),
                u.getLockUntil() == null ? null : TIME_FMT.format(u.getLockUntil()),
                u.getCreatedAt() == null ? null : TIME_FMT.format(u.getCreatedAt()),
                u.getDeptId(), deptName, classNames(u));
    }

    /** 辅导员账号显示其管理班级，其它角色为空 */
    private String classNames(SysUser u) {
        if (!"COUNSELOR".equals(u.getRoleCode()) || u.getTeacherId() == null) {
            return "";
        }
        List<Long> ids = advisorRepository.findByTeacherId(u.getTeacherId()).stream()
                .map(com.yunorange.edu.domain.ClassAdvisor::getClassId).toList();
        if (ids.isEmpty()) {
            return "";
        }
        return classInfoRepository.findAllWithMajor().stream()
                .filter(c -> ids.contains(c.getId()))
                .map(com.yunorange.edu.domain.ClassInfo::getClassName)
                .collect(java.util.stream.Collectors.joining("、"));
    }
}
