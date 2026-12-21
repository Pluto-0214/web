package com.yunorange.edu.common;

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
            Map.entry("AuthController.forgotCode", "忘记密码-申请验证码"),
            Map.entry("AuthController.forgotReset", "忘记密码-重置密码"),
            Map.entry("StudentController.create", "新增学籍"),
            Map.entry("StudentController.update", "修改学籍"),
            Map.entry("StudentController.delete", "删除学籍"),
            Map.entry("ScoreController.save", "保存成绩"),
            Map.entry("ScoreController.create", "新增成绩"),
            Map.entry("ScoreController.delete", "删除成绩"),
            Map.entry("StatusChangeController.apply", "创建异动申请"),
            Map.entry("StatusChangeController.submit", "提交异动申请"),
            Map.entry("StatusChangeController.teacherAudit", "辅导员审核"),
            Map.entry("StatusChangeController.audit", "教务处终审"),
            Map.entry("StatusChangeController.archive", "异动归档"),
            Map.entry("StatusChangeController.withdraw", "撤回异动申请"),
            Map.entry("StatusChangeController.delete", "删除异动草稿"),
            Map.entry("WarningController.generate", "生成学业预警"),
            Map.entry("WarningController.handle", "处理学业预警"),
            Map.entry("TeacherController.create", "新增教师"),
            Map.entry("TeacherController.delete", "删除教师"),
            Map.entry("GraduationController.manualAudit", "毕业资格手动审核"),
            Map.entry("UserController.assignClasses", "分配辅导员管理班级"),
            Map.entry("TeacherController.assignClasses", "指定辅导员管理班级"),
            Map.entry("StatusChangeController.update", "修改异动申请"),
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
        // 登录由 AuthService 单独记录，这里跳过避免一条操作两条日志
        if ("login".equals(method.getName())) {
            return;
        }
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
