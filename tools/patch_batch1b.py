# -*- coding: utf-8 -*-
"""第 1 批后端改动（二）：成绩留痕/增删、日志查询、密码策略与令牌版本。"""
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


# ---------- 1. ScoreRepository：重复校验 ----------
s = read("repository\\ScoreRepository.java")
s = rep(s, "    /** 删除学籍前检查引用 */",
"""    /** 新增成绩时检查同一学生/课程/学期是否已有记录 */
    boolean existsByStudent_IdAndCourse_IdAndSemester(Long studentId, Long courseId, String semester);

    /** 删除学籍前检查引用 */""", "ScoreRepository exists")
write("repository\\ScoreRepository.java", s)

# ---------- 2. ScoreService：留痕 + 新增 + 删除 + 日志查询 ----------
s = read("service\\ScoreService.java")
s = rep(s, """    private final TeacherService teacherService;
    private final CurrentUser currentUser;

    public ScoreService(ScoreRepository scoreRepository,
                        CourseTeacherRepository courseTeacherRepository,
                        CourseRepository courseRepository,
                        TeacherService teacherService,
                        CurrentUser currentUser) {""",
"""    private final TeacherService teacherService;
    private final CurrentUser currentUser;
    private final com.yunorange.edu.repository.ScoreChangeLogRepository changeLogRepository;
    private final com.yunorange.edu.repository.StudentRepository studentRepository;

    public ScoreService(ScoreRepository scoreRepository,
                        CourseTeacherRepository courseTeacherRepository,
                        CourseRepository courseRepository,
                        TeacherService teacherService,
                        CurrentUser currentUser,
                        com.yunorange.edu.repository.ScoreChangeLogRepository changeLogRepository,
                        com.yunorange.edu.repository.StudentRepository studentRepository) {""", "ScoreService 构造")

s = rep(s, """        this.teacherService = teacherService;
        this.currentUser = currentUser;
    }""",
"""        this.teacherService = teacherService;
        this.currentUser = currentUser;
        this.changeLogRepository = changeLogRepository;
        this.studentRepository = studentRepository;
    }""", "ScoreService 赋值")

s = rep(s, """        double rounded = CreditService.round2(totalScore);
        boolean pass = rounded >= 60;
        s.setTotalScore(rounded);
        s.setGradePoint(pass ? CreditService.round2((rounded - 50) / 10.0) : 0);
        s.setIsPass(pass ? 1 : 0);
        scoreRepository.save(s);

        return new Dtos.ScoreEntryRow(s.getId(), s.getCourse().getId(), s.getCourse().getCourseName(),
                s.getStudent().getStudentNo(), s.getSemester(), s.getTotalScore(), s.getGradePoint(), s.getIsPass());
    }""",
"""        double old = s.getTotalScore();
        double rounded = CreditService.round2(totalScore);
        boolean pass = rounded >= 60;
        s.setTotalScore(rounded);
        s.setGradePoint(pass ? CreditService.round2((rounded - 50) / 10.0) : 0);
        s.setIsPass(pass ? 1 : 0);
        scoreRepository.save(s);

        // 留痕：只有分数真的变了才记，避免「点一次保存就多一条」
        if (Math.abs(old - rounded) > 0.001) {
            log(s, "UPDATE", old, rounded);
        }

        return new Dtos.ScoreEntryRow(s.getId(), s.getCourse().getId(), s.getCourse().getCourseName(),
                s.getStudent().getStudentNo(), s.getSemester(), s.getTotalScore(), s.getGradePoint(), s.getIsPass());
    }

    /** 新增成绩行（转专业补修、重修等没有原始记录时） */
    @Transactional
    public Dtos.ScoreEntryRow createScore(Dtos.ScoreCreateRequest req) {
        if (req == null || req.courseId() == null || !StringUtils.hasText(req.studentNo())) {
            throw new BusinessException("请选择课程并填写学号");
        }
        if (req.totalScore() == null || req.totalScore() < 0 || req.totalScore() > 100) {
            throw new BusinessException("成绩必须在 0~100 之间");
        }
        checkMyCourse(req.courseId());
        String semester = StringUtils.hasText(req.semester()) ? req.semester().trim() : "2025-2026-1";
        var student = studentRepository.findByStudentNo(req.studentNo().trim())
                .orElseThrow(() -> new BusinessException("学号不存在：" + req.studentNo()));
        var course = courseRepository.findById(req.courseId())
                .orElseThrow(() -> new BusinessException("课程不存在：" + req.courseId()));
        if (scoreRepository.existsByStudent_IdAndCourse_IdAndSemester(student.getId(), course.getId(), semester)) {
            throw new BusinessException(409, "该学生在该学期已有这门课的成绩，请直接修改原记录");
        }

        Score s = new Score();
        s.setStudent(student);
        s.setCourse(course);
        s.setSemester(semester);
        double rounded = CreditService.round2(req.totalScore());
        boolean pass = rounded >= 60;
        s.setTotalScore(rounded);
        s.setGradePoint(pass ? CreditService.round2((rounded - 50) / 10.0) : 0);
        s.setIsPass(pass ? 1 : 0);
        s.setExamType(StringUtils.hasText(req.examType()) ? req.examType() : "正考");
        scoreRepository.save(s);
        log(s, "CREATE", null, rounded);

        return new Dtos.ScoreEntryRow(s.getId(), course.getId(), course.getCourseName(),
                student.getStudentNo(), semester, s.getTotalScore(), s.getGradePoint(), s.getIsPass());
    }

    /** 删除成绩行（只删自己课程的） */
    @Transactional
    public void deleteScore(Long scoreId) {
        Score s = scoreRepository.findById(scoreId)
                .orElseThrow(() -> new BusinessException("成绩记录不存在：" + scoreId));
        checkMyCourse(s.getCourse().getId());
        log(s, "DELETE", s.getTotalScore(), null);
        scoreRepository.delete(s);
    }

    /** 某条成绩的修改记录 */
    @Transactional(readOnly = true)
    public java.util.List<Dtos.ScoreLogRow> logs(Long scoreId) {
        Score s = scoreRepository.findById(scoreId)
                .orElseThrow(() -> new BusinessException("成绩记录不存在：" + scoreId));
        checkMyCourse(s.getCourse().getId());
        return changeLogRepository.findByScoreIdOrderByCreatedAtDesc(scoreId).stream()
                .map(l -> new Dtos.ScoreLogRow(l.getId(), l.getScoreId(), l.getStudentNo(), l.getCourseName(),
                        l.getSemester(), l.getOldScore(), l.getNewScore(), l.getAction(), l.getOperator(),
                        l.getCreatedAt() == null ? null : TIME_FMT.format(l.getCreatedAt())))
                .toList();
    }

    private static final java.time.format.DateTimeFormatter TIME_FMT =
            java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");

    private void log(Score s, String action, Double oldScore, Double newScore) {
        com.yunorange.edu.domain.SysUser op = currentUser.get();
        var l = new com.yunorange.edu.domain.ScoreChangeLog();
        l.setScoreId(s.getId());
        l.setStudentNo(s.getStudent().getStudentNo());
        l.setCourseName(s.getCourse().getCourseName());
        l.setSemester(s.getSemester());
        l.setOldScore(oldScore);
        l.setNewScore(newScore);
        l.setAction(action);
        l.setOperator(op.getRealName());
        l.setOperatorId(op.getId());
        changeLogRepository.save(l);
    }""", "ScoreService 留痕/增删")
write("service\\ScoreService.java", s)

# ---------- 3. ScoreController：新增/删除/修改记录 ----------
s = read("web\\ScoreController.java")
s = rep(s, """    @GetMapping("/page")""",
"""    @PostMapping
    @PreAuthorize("hasRole('TEACHER')")
    @Operation(summary = "新增成绩行", description = "转专业补修、重修等没有原始成绩记录时使用")
    public ApiResponse<Dtos.ScoreEntryRow> create(@RequestBody Dtos.ScoreCreateRequest req) {
        return ApiResponse.ok("已新增成绩", scoreService.createScore(req));
    }

    @DeleteMapping("/{scoreId}")
    @PreAuthorize("hasRole('TEACHER')")
    @Operation(summary = "删除成绩行")
    public ApiResponse<Void> delete(@PathVariable Long scoreId) {
        scoreService.deleteScore(scoreId);
        return ApiResponse.ok("已删除成分", null);
    }

    @GetMapping("/{scoreId}/logs")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN','AFFAIRS')")
    @Operation(summary = "成绩修改记录", description = "旧值 → 新值、操作人、时间")
    public ApiResponse<java.util.List<Dtos.ScoreLogRow>> logs(@PathVariable Long scoreId) {
        return ApiResponse.ok(scoreService.logs(scoreId));
    }

    @GetMapping("/page")""", "ScoreController 新增/删除/记录")
write("web\\ScoreController.java", s)

# ---------- 4. AuthService：密码策略、有效期、令牌版本 ----------
s = read("service\\AuthService.java")
s = rep(s, """    private final LoginAttemptService attemptService;""",
"""    private final LoginAttemptService attemptService;

    @org.springframework.beans.factory.annotation.Value("${app.security.force-change-on-first-login:true}")
    private boolean forceChangeOnFirstLogin;

    @org.springframework.beans.factory.annotation.Value("${app.security.password-expire-days:180}")
    private long passwordExpireDays;""", "AuthService 配置字段")

s = rep(s, """        String token = jwtService.issue(user.getId(), user.getUsername(), user.getRealName(), user.getRoleCode());""",
"""        int ver = user.getTokenVersion() == null ? 0 : user.getTokenVersion();
        String token = jwtService.issue(user.getId(), user.getUsername(), user.getRealName(), user.getRoleCode(), ver);""",
        "AuthService 签发带版本")

s = rep(s, """        if (req.newPassword().trim().length() < 6) {
            throw new BusinessException("新密码至少 6 位");
        }
        if (req.newPassword().trim().equals(req.oldPassword())) {
            throw new BusinessException("新密码不能与原密码相同");
        }""",
"""        String newPwd = req.newPassword().trim();
        if (newPwd.length() < 8) {
            throw new BusinessException("新密码至少 8 位");
        }
        if (!newPwd.matches(".*[A-Za-z].*") || !newPwd.matches(".*\\\\d.*")) {
            throw new BusinessException("新密码必须同时包含字母和数字");
        }
        if (newPwd.equals(req.oldPassword())) {
            throw new BusinessException("新密码不能与原密码相同");
        }""", "AuthService 密码复杂度")

s = rep(s, """        user.setPassword(passwordEncoder.encode(req.newPassword().trim()));
        user.setMustChangePassword(0);
        user.setFailCount(0);
        user.setLockUntil(null);
        userRepository.save(user);""",
"""        user.setPassword(passwordEncoder.encode(newPwd));
        user.setMustChangePassword(0);
        user.setPasswordChangedAt(LocalDateTime.now());
        // 令牌版本 +1：改密后其他设备上的旧令牌立即失效
        user.setTokenVersion((user.getTokenVersion() == null ? 0 : user.getTokenVersion()) + 1);
        user.setFailCount(0);
        user.setLockUntil(null);
        userRepository.save(user);""", "AuthService 改密后版本+1")

s = rep(s, """    private Dtos.UserInfo toInfo(SysUser user) {
        return new Dtos.UserInfo(user.getId(), user.getUsername(), user.getRealName(),
                user.getRoleCode(), permissionService.roleName(user.getRoleCode()),
                permissionService.permissionsOf(user.getRoleCode()),
                user.getMustChangePassword() != null && user.getMustChangePassword() == 1);
    }""",
"""    private Dtos.UserInfo toInfo(SysUser user) {
        return new Dtos.UserInfo(user.getId(), user.getUsername(), user.getRealName(),
                user.getRoleCode(), permissionService.roleName(user.getRoleCode()),
                permissionService.permissionsOf(user.getRoleCode()),
                mustChangePassword(user));
    }

    /**
     * 是否需要改密：首登标记 + 密码有效期，都受 app.security.force-change-on-first-login 总开关控制。
     */
    private boolean mustChangePassword(SysUser user) {
        if (!forceChangeOnFirstLogin) {
            return false;
        }
        if (user.getMustChangePassword() != null && user.getMustChangePassword() == 1) {
            return true;
        }
        if (passwordExpireDays > 0 && user.getPasswordChangedAt() != null) {
            return user.getPasswordChangedAt().plusDays(passwordExpireDays).isBefore(LocalDateTime.now());
        }
        return false;
    }""", "AuthService toInfo 策略")
write("service\\AuthService.java", s)

# ---------- 5. JwtService：ver claim ----------
s = read("config\\JwtService.java")
s = rep(s, """    public String issue(Long userId, String username, String realName, String roleCode) {
        Date now = new Date();
        return Jwts.builder()
                .subject(username)
                .claim("uid", userId)
                .claim("name", realName)
                .claim("role", roleCode)
                .issuedAt(now)
                .expiration(new Date(now.getTime() + ttlMillis))
                .signWith(key)
                .compact();
    }""",
"""    public String issue(Long userId, String username, String realName, String roleCode) {
        return issue(userId, username, realName, roleCode, 0);
    }

    /** ver 是账号的令牌版本：用户改密后版本 +1，旧令牌验签通过但版本对不上，会被过滤器拒绝 */
    public String issue(Long userId, String username, String realName, String roleCode, int version) {
        Date now = new Date();
        return Jwts.builder()
                .subject(username)
                .claim("uid", userId)
                .claim("name", realName)
                .claim("role", roleCode)
                .claim("ver", version)
                .issuedAt(now)
                .expiration(new Date(now.getTime() + ttlMillis))
                .signWith(key)
                .compact();
    }""", "JwtService issue ver")
write("config\\JwtService.java", s)

# ---------- 6. JwtAuthFilter：版本与启用状态校验 ----------
s = read("config\\JwtAuthFilter.java")
s = rep(s, """    private final JwtService jwtService;

    public JwtAuthFilter(JwtService jwtService) {
        this.jwtService = jwtService;
    }""",
"""    private final JwtService jwtService;
    private final com.yunorange.edu.repository.SysUserRepository userRepository;

    public JwtAuthFilter(JwtService jwtService, com.yunorange.edu.repository.SysUserRepository userRepository) {
        this.jwtService = jwtService;
        this.userRepository = userRepository;
    }""", "JwtAuthFilter 构造")

s = rep(s, """                Claims claims = jwtService.parse(token);
                String username = claims.getSubject();
                String role = claims.get("role", String.class);
                var auth = new UsernamePasswordAuthenticationToken(
                        username, null, List.of(new SimpleGrantedAuthority("ROLE_" + role)));
                SecurityContextHolder.getContext().setAuthentication(auth);""",
"""                Claims claims = jwtService.parse(token);
                String username = claims.getSubject();
                String role = claims.get("role", String.class);

                // 校验账号仍存在、未被禁用、且令牌版本与账号一致（改密后旧令牌作废）
                Integer claimVer = claims.get("ver", Integer.class);
                var user = userRepository.findByUsername(username).orElse(null);
                if (user == null || user.getStatus() == null || user.getStatus() != 1) {
                    SecurityContextHolder.clearContext();
                    chain.doFilter(request, response);
                    return;
                }
                int serverVer = user.getTokenVersion() == null ? 0 : user.getTokenVersion();
                int tokenVer = claimVer == null ? 0 : claimVer;
                if (serverVer != tokenVer) {
                    SecurityContextHolder.clearContext();
                    chain.doFilter(request, response);
                    return;
                }

                var auth = new UsernamePasswordAuthenticationToken(
                        username, null, List.of(new SimpleGrantedAuthority("ROLE_" + role)));
                SecurityContextHolder.getContext().setAuthentication(auth);""", "JwtAuthFilter 校验")
write("config\\JwtAuthFilter.java", s)

# ---------- 7. SecurityConfig：注入 userRepository ----------
s = read("config\\SecurityConfig.java")
s = rep(s, """    public SecurityFilterChain filterChain(HttpSecurity http, JwtService jwtService) throws Exception {""",
"""    public SecurityFilterChain filterChain(HttpSecurity http, JwtService jwtService,
                                           com.yunorange.edu.repository.SysUserRepository userRepository) throws Exception {""",
        "SecurityConfig 参数")
s = rep(s, """.addFilterBefore(new JwtAuthFilter(jwtService), UsernamePasswordAuthenticationFilter.class);""",
""".addFilterBefore(new JwtAuthFilter(jwtService, userRepository), UsernamePasswordAuthenticationFilter.class);""",
        "SecurityConfig 过滤器")
write("config\\SecurityConfig.java", s)

# ---------- 8. PermissionService：日志查看权限 ----------
s = read("service\\PermissionService.java")
s = rep(s, """    public static final String NOTICE_VIEW = "notice:view";""",
"""    public static final String NOTICE_VIEW = "notice:view";
    public static final String LOG_VIEW = "log:view";""", "权限码 LOG_VIEW")
s = rep(s, """            "ADMIN", List.of(DASHBOARD_VIEW, STUDENT_VIEW, STUDENT_EDIT, CHANGE_VIEW, CHANGE_AUDIT,
                    CHANGE_ARCHIVE, GRADUATION_AUDIT, WARNING_VIEW, USER_MANAGE, TEACHER_MANAGE,
                    SCORE_VIEW, NOTICE_VIEW),""",
"""            "ADMIN", List.of(DASHBOARD_VIEW, STUDENT_VIEW, STUDENT_EDIT, CHANGE_VIEW, CHANGE_AUDIT,
                    CHANGE_ARCHIVE, GRADUATION_AUDIT, WARNING_VIEW, USER_MANAGE, TEACHER_MANAGE,
                    SCORE_VIEW, NOTICE_VIEW, LOG_VIEW),""", "ADMIN 加 LOG_VIEW")
s = rep(s, """            "AFFAIRS", List.of(DASHBOARD_VIEW, STUDENT_VIEW, STUDENT_EDIT, CHANGE_VIEW, CHANGE_AUDIT,
                    CHANGE_ARCHIVE, GRADUATION_AUDIT, WARNING_VIEW, TEACHER_MANAGE, SCORE_VIEW, NOTICE_VIEW),""",
"""            "AFFAIRS", List.of(DASHBOARD_VIEW, STUDENT_VIEW, STUDENT_EDIT, CHANGE_VIEW, CHANGE_AUDIT,
                    CHANGE_ARCHIVE, GRADUATION_AUDIT, WARNING_VIEW, TEACHER_MANAGE, SCORE_VIEW, NOTICE_VIEW,
                    LOG_VIEW),""", "AFFAIRS 加 LOG_VIEW")
write("service\\PermissionService.java", s)

# ---------- 9. application.yml：安全策略配置 ----------
p = r"D:\JavaClass\Final_Project\src\main\resources\application.yml"
s = io.open(p, encoding="utf-8").read()
if "security:" not in s:
    s = s.replace("""    secret: yunorange-edu-affairs-2026-demo-secret-key-please-change-me
    ttl-hours: 8""",
"""    secret: yunorange-edu-affairs-2026-demo-secret-key-please-change-me
    ttl-hours: 8
  # 密码策略（第 1 批）
  security:
    # 总开关：true 时首登必须改密、密码过期也要改
    force-change-on-first-login: true
    # 密码有效期（天），0 表示不限制
    password-expire-days: 180""")
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    LOG.append("ok: application.yml security")
else:
    LOG.append("!! application.yml 已有 security")

# ---------- 10. LogController：操作日志查询 ----------
write("web\\LogController.java", r'''package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.domain.OperationLog;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.OperationLogRepository;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.util.StringUtils;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;

/** 操作日志查询接口（管理员 / 教务审计用）。 */
@RestController
@RequestMapping("/api/logs")
@Tag(name = "操作日志", description = "登录与业务操作留痕查询")
public class LogController {

    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");

    private final OperationLogRepository logRepository;

    public LogController(OperationLogRepository logRepository) {
        this.logRepository = logRepository;
    }

    @GetMapping("/page")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "操作日志分页", description = "可按账号、动作与日期范围过滤")
    public ApiResponse<PageResult<Dtos.LogRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int size,
            @RequestParam(required = false) String username,
            @RequestParam(required = false) String action,
            @RequestParam(required = false) String from,
            @RequestParam(required = false) String to) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        Specification<OperationLog> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (StringUtils.hasText(username)) {
                ps.add(cb.like(root.get("username"), "%" + username.trim() + "%"));
            }
            if (StringUtils.hasText(action)) {
                ps.add(cb.like(root.get("action"), "%" + action.trim() + "%"));
            }
            if (StringUtils.hasText(from)) {
                ps.add(cb.greaterThanOrEqualTo(root.get("createdAt"), LocalDate.parse(from).atStartOfDay()));
            }
            if (StringUtils.hasText(to)) {
                ps.add(cb.lessThanOrEqualTo(root.get("createdAt"),
                        LocalDate.parse(to).atTime(23, 59, 59)));
            }
            return cb.and(ps.toArray(new Predicate[0]));
        };

        Page<OperationLog> data = logRepository.findAll(spec,
                PageRequest.of(safePage - 1, safeSize, Sort.by(Sort.Direction.DESC, "createdAt")));
        List<Dtos.LogRow> rows = data.getContent().stream()
                .map(l -> new Dtos.LogRow(l.getId(), l.getUsername(), l.getAction(), l.getDetail(), l.getIp(),
                        l.getCreatedAt() == null ? null : TIME_FMT.format(l.getCreatedAt())))
                .toList();
        return ApiResponse.ok(PageResult.of(rows, data.getTotalElements(), safePage, safeSize));
    }
}
''')
LOG.append("ok: LogController 新建")

io.open(r"D:\JavaClass\Final_Project\tools\_patch1b_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
