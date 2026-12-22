# -*- coding: utf-8 -*-
"""第 1 批后端改动（一）：日志 AOP 重写、实体字段、成绩留痕/增删、预警留痕、异动撤回。"""
import io
import re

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


# ---------- 1. OpLogAspect 改为覆盖所有写操作（无需逐个方法加注解） ----------
write("common\\OpLogAspect.java", r'''package com.yunorange.edu.common;

import com.yunorange.edu.domain.OperationLog;
import com.yunorange.edu.repository.OperationLogRepository;
import jakarta.servlet.http.HttpServletRequest;
import org.aspectj.lang.ProceedingJoinPoint;
import org.aspectj.lang.annotation.Around;
import org.aspectj.lang.annotation.Aspect;
import org.aspectj.lang.reflect.MethodSignature;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import java.lang.reflect.Method;
import java.util.Arrays;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 操作日志切面。
 *
 * <p>切点覆盖 web 包下所有 POST / PUT / DELETE 方法，也就是说「所有会改数据的接口」
 * 都会留痕，不需要每个方法手工加注解（登录接口由 AuthService 单独记）。</p>
 *
 * <p>动作名优先取 {@link OpLog} 注解，否则按「控制器.方法」查内置中文名表；
 * 参数做脱敏与截断，写库失败不影响业务。</p>
 */
@Aspect
@Component
public class OpLogAspect {

    private static final Map<String, String> NAMES = Map.ofEntries(
            Map.entry("AuthController.changePassword", "修改密码"),
            Map.entry("StudentController.create", "新增学籍"),
            Map.entry("StudentController.update", "修改学籍"),
            Map.entry("StudentController.delete", "删除学籍"),
            Map.entry("ScoreController.save", "保存成绩"),
            Map.entry("ScoreController.create", "新增成绩"),
            Map.entry("ScoreController.delete", "删除成绩"),
            Map.entry("StatusChangeController.apply", "创建异动申请"),
            Map.entry("StatusChangeController.submit", "提交异动申请"),
            Map.entry("StatusChangeController.teacherAudit", "辅导员审核"),
            Map.entry("StatusChangeController.audit", "院系教务终审"),
            Map.entry("StatusChangeController.archive", "异动归档"),
            Map.entry("StatusChangeController.withdraw", "撤回异动申请"),
            Map.entry("StatusChangeController.delete", "删除异动草稿"),
            Map.entry("WarningController.generate", "生成学业预警"),
            Map.entry("WarningController.handle", "处理学业预警"),
            Map.entry("TeacherController.create", "新增教师"),
            Map.entry("TeacherController.toggle", "教师启停用"),
            Map.entry("TeacherController.resetPassword", "重置教师密码"),
            Map.entry("UserController.update", "修改用户角色/状态"),
            Map.entry("UserController.resetPassword", "重置用户密码"),
            Map.entry("UserController.unlock", "解锁用户"),
            Map.entry("GraduationController.batch", "批量毕业预审"),
            Map.entry("NotificationController.read", "标记通知已读"),
            Map.entry("NotificationController.readAll", "全部通知已读"),
            Map.entry("ExportController.exportStudents", "导出学籍名册"),
            Map.entry("ExportController.exportGraduation", "导出毕业审核结果")
    );

    private final OperationLogRepository logRepository;

    public OpLogAspect(OperationLogRepository logRepository) {
        this.logRepository = logRepository;
    }

    @Around("execution(* com.yunorange.edu.web..*(..)) && "
            + "(@annotation(org.springframework.web.bind.annotation.PostMapping) || "
            + "@annotation(org.springframework.web.bind.annotation.PutMapping) || "
            + "@annotation(org.springframework.web.bind.annotation.DeleteMapping) || "
            + "@annotation(org.springframework.web.bind.annotation.GetMapping) && target(com.yunorange.edu.web.ExportController))")
    public Object around(ProceedingJoinPoint pjp) throws Throwable {
        Object result = pjp.proceed();
        try {
            record(pjp);
        } catch (Exception ignored) {
            // 日志失败不能影响业务
        }
        return result;
    }

    private void record(ProceedingJoinPoint pjp) {
        MethodSignature sig = (MethodSignature) pjp.getSignature();
        Method method = sig.getMethod();
        OpLog ann = method.getAnnotation(OpLog.class);
        String key = method.getDeclaringClass().getSimpleName() + "." + method.getName();
        String action = ann != null ? ann.value() : NAMES.getOrDefault(key, key);

        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        String username = (auth == null || auth.getName() == null) ? "anonymous" : auth.getName();

        String args = Arrays.stream(pjp.getArgs())
                .filter(a -> !(a instanceof HttpServletRequest) && !(a instanceof Authentication)
                        && a != null && !a.getClass().getName().startsWith("jakarta.servlet"))
                .map(this::safeArg)
                .collect(Collectors.joining(", "));
        String detail = method.getName() + "(" + args + ")";
        if (detail.length() > 240) {
            detail = detail.substring(0, 240);
        }

        String ip = null;
        ServletRequestAttributes attrs = (ServletRequestAttributes) RequestContextHolder.getRequestAttributes();
        if (attrs != null) {
            ip = attrs.getRequest().getRemoteAddr();
        }

        OperationLog log = new OperationLog();
        log.setUsername(username);
        log.setAction(action);
        log.setDetail(detail);
        log.setIp(ip);
        logRepository.save(log);
    }

    private String safeArg(Object arg) {
        if (arg == null) {
            return "null";
        }
        String s = String.valueOf(arg);
        s = s.replaceAll("(?i)(password|oldPassword|newPassword)\\s*=\\s*[^,)\\]]+", "$1=***");
        if (s.length() > 80) {
            s = s.substring(0, 80) + "…";
        }
        return s;
    }
}
''')

# ---------- 2. SysUser 增加密码策略字段 ----------
s = read("domain\\SysUser.java")
s = rep(s, """    @Column(name = "real_name", nullable = false, length = 50)""",
"""    /** 最近一次修改/设置密码的时间（密码有效期从这里算） */
    @Column(name = "password_changed_at")
    private java.time.LocalDateTime passwordChangedAt;

    /** 令牌版本：改密后 +1，使旧令牌立即失效 */
    @Column(name = "token_version", nullable = false)
    private Integer tokenVersion = 0;

    @Column(name = "real_name", nullable = false, length = 50)""", "SysUser 字段")
write("domain\\SysUser.java", s)

# ---------- 3. WarningRecord 处理留痕 ----------
s = read("domain\\WarningRecord.java")
s = rep(s, """    @Column(nullable = false, length = 10)
    private String status = "未处理";""",
"""    @Column(nullable = false, length = 10)
    private String status = "未处理";

    /** 处理人 / 处理时间 / 处理说明（留痕） */
    @Column(name = "handled_by", length = 50)
    private String handledBy;

    @Column(name = "handled_at")
    private LocalDateTime handledAt;

    @Column(name = "handle_note", length = 255)
    private String handleNote;""", "WarningRecord 字段")
write("domain\\WarningRecord.java", s)

# ---------- 4. OperationLogRepository 支持动态查询 ----------
s = read("repository\\OperationLogRepository.java")
s = rep(s, "import org.springframework.data.jpa.repository.JpaRepository;",
        "import org.springframework.data.jpa.repository.JpaRepository;\nimport org.springframework.data.jpa.repository.JpaSpecificationExecutor;", "LogRepo import")
s = rep(s, "public interface OperationLogRepository extends JpaRepository<OperationLog, Long> {",
        "public interface OperationLogRepository extends JpaRepository<OperationLog, Long>, JpaSpecificationExecutor<OperationLog> {", "LogRepo spec")
write("repository\\OperationLogRepository.java", s)

# ---------- 5. Dtos 增加行类型 ----------
s = read("dto\\Dtos.java")
s = rep(s, """    /** 修改密码（首次登录注册 / 后续自助修改） */
    public record ChangePasswordRequest(String oldPassword, String newPassword) {
    }""",
"""    /** 修改密码（首次登录注册 / 后续自助修改） */
    public record ChangePasswordRequest(String oldPassword, String newPassword) {
    }

    /** 操作日志行（管理员审计用） */
    public record LogRow(Long id, String username, String action, String detail, String ip, String createdAt) {
    }

    /** 成绩修改留痕行 */
    public record ScoreLogRow(Long id, Long scoreId, String studentNo, String courseName, String semester,
                              Double oldScore, Double newScore, String action, String operator, String createdAt) {
    }

    /** 新增成绩行（转专业补修、重修等没有原始成绩记录时用） */
    public record ScoreCreateRequest(Long courseId, String studentNo, String semester,
                                     Double totalScore, String examType) {
    }""", "Dtos 新行类型")

s = rep(s, """    public record WarningRow(Long id, Long studentId, String studentNo, String studentName,
                             String className, String semester, String warningType,
                             String detail, String status, String createdAt) {
    }""",
"""    public record WarningRow(Long id, Long studentId, String studentNo, String studentName,
                             String className, String semester, String warningType,
                             String detail, String status, String handledBy, String handledAt,
                             String handleNote, String createdAt) {
    }""", "Dtos WarningRow 字段")
write("dto\\Dtos.java", s)

# ---------- 6. WarningService：处理留痕 + page 映射 ----------
s = read("service\\WarningService.java")
s = rep(s, """                w.getSemester(), w.getWarningType(), w.getDetail(), w.getStatus(),
                w.getCreatedAt() == null ? null : TIME_FMT.format(w.getCreatedAt()))).toList();""",
"""                w.getSemester(), w.getWarningType(), w.getDetail(), w.getStatus(),
                w.getHandledBy(),
                w.getHandledAt() == null ? null : TIME_FMT.format(w.getHandledAt()),
                w.getHandleNote(),
                w.getCreatedAt() == null ? null : TIME_FMT.format(w.getCreatedAt()))).toList();""", "Warning page 映射")

s = rep(s, """    /** 标记预警已处理 */
    @Transactional
    public void handle(Long id) {
        WarningRecord w = warningRepository.findById(id)
                .orElseThrow(() -> new BusinessException("预警记录不存在：" + id));
        w.setStatus("已处理");
        warningRepository.save(w);
    }""",
"""    /** 处理预警：记录处理人、处理时间与处理说明 */
    @Transactional
    public void handle(Long id, String operator, String note) {
        WarningRecord w = warningRepository.findById(id)
                .orElseThrow(() -> new BusinessException("预警记录不存在：" + id));
        if ("已处理".equals(w.getStatus())) {
            throw new BusinessException(409, "该预警已被处理");
        }
        w.setStatus("已处理");
        w.setHandledBy(operator);
        w.setHandledAt(java.time.LocalDateTime.now());
        w.setHandleNote(note == null ? null : (note.length() > 250 ? note.substring(0, 250) : note));
        warningRepository.save(w);
    }""", "Warning handle 留痕")
write("service\\WarningService.java", s)

# ---------- 7. WarningController：handle 带参数 ----------
s = read("web\\WarningController.java")
s = rep(s, """    @PostMapping("/{id}/handle")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Void> handle(@PathVariable Long id) {
        warningService.handle(id);
        return ApiResponse.ok("已标记为处理", null);
    }""",
"""    @PostMapping("/{id}/handle")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Void> handle(@PathVariable Long id,
                                    @RequestParam(required = false) String note,
                                    org.springframework.security.core.Authentication auth) {
        warningService.handle(id, auth.getName(), note);
        return ApiResponse.ok("已标记为处理", null);
    }""", "WarningController handle")
write("web\\WarningController.java", s)

# ---------- 8. StatusChangeService：撤回 / 删除草稿 ----------
s = read("service\\StatusChangeService.java")
s = rep(s, """    /* ==================== 辅导员：第一关审核 ==================== */""",
"""    /** 学生撤回：待辅导员审核 → 回到草稿；管理员/教务也可处理 */
    @Transactional
    public Dtos.StatusChangeRow withdraw(Long id) {
        StudentStatusChange c = get(id);
        checkOwn(c);
        if (!"PENDING_TEACHER".equals(c.getStatus())) {
            throw new BusinessException(409, "只有「待辅导员审核」的申请可以撤回，当前状态：" + statusText(c.getStatus()));
        }
        c.setStatus("DRAFT");
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);
        return toRow(c);
    }

    /** 删除草稿：只有草稿状态、且是本人（或管理员/教务）才能删 */
    @Transactional
    public void deleteDraft(Long id) {
        StudentStatusChange c = get(id);
        checkOwn(c);
        if (!"DRAFT".equals(c.getStatus())) {
            throw new BusinessException(409, "只有草稿可以删除，已提交的申请请走撤回流程");
        }
        changeRepository.delete(c);
    }

    private void checkOwn(StudentStatusChange c) {
        if ("ADMIN".equals(currentUser.role()) || "AFFAIRS".equals(currentUser.role())) {
            return;
        }
        Long own = studentRepository.findByUserId(currentUser.id())
                .map(Student::getId).orElse(null);
        if (own == null || !own.equals(c.getStudent().getId())) {
            throw new BusinessException(403, "只能操作自己的申请");
        }
    }

    /* ==================== 辅导员：第一关审核 ==================== */""", "StatusChange withdraw/delete")
write("service\\StatusChangeService.java", s)

# ---------- 9. StatusChangeController：新增撤回 / 删除 ----------
s = read("web\\StatusChangeController.java")
s = rep(s, """    @PostMapping("/{id}/archive")""",
"""    @PostMapping("/{id}/withdraw")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS','STUDENT')")
    @Operation(summary = "撤回申请", description = "待辅导员审核 → 回到草稿，可修改后重新提交")
    public ApiResponse<Dtos.StatusChangeRow> withdraw(@PathVariable Long id) {
        return ApiResponse.ok("已撤回到草稿", service.withdraw(id));
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS','STUDENT')")
    @Operation(summary = "删除草稿", description = "只有草稿状态可以删除")
    public ApiResponse<Void> delete(@PathVariable Long id) {
        service.deleteDraft(id);
        return ApiResponse.ok("草稿已删除", null);
    }

    @PostMapping("/{id}/archive")""", "StatusChangeController withdraw/delete")
write("web\\StatusChangeController.java", s)

io.open(r"D:\JavaClass\Final_Project\tools\_patch1_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
