package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.domain.OperationLog;
import com.yunorange.edu.domain.PasswordResetCode;
import com.yunorange.edu.domain.Student;
import com.yunorange.edu.domain.SysUser;
import com.yunorange.edu.domain.Teacher;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.OperationLogRepository;
import com.yunorange.edu.repository.PasswordResetCodeRepository;
import com.yunorange.edu.repository.StudentRepository;
import com.yunorange.edu.repository.SysUserRepository;
import com.yunorange.edu.repository.TeacherRepository;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.security.SecureRandom;
import java.time.Duration;
import java.time.LocalDateTime;

/**
 * 忘记密码（自助找回）：
 * <ol>
 *   <li>输入账号申请验证码：6 位数字、5 分钟有效、60 秒内不重复发送、最多校验 5 次；</li>
 *   <li>输入验证码 + 新密码：新密码规则与改密一致（至少 8 位且同时含字母和数字），
 *       不能是初始密码 123456 或与原密码相同；</li>
 *   <li>重置成功后旧令牌全部失效（令牌版本 +1），需要重新登录。</li>
 * </ol>
 *
 * <p>说明：课程演示环境没有接入短信/邮箱通道，验证码在接口响应里返回并由页面显示；
 * 生产环境应改为短信或邮件发送，此处仅为演示。</p>
 */
@Service
public class PasswordResetService {

    private static final int CODE_EXPIRE_MINUTES = 5;
    private static final int RESEND_SECONDS = 60;
    private static final int MAX_ATTEMPTS = 5;
    private static final String INITIAL_PASSWORD = "123456";

    private final SysUserRepository userRepository;
    private final PasswordResetCodeRepository resetRepository;
    private final StudentRepository studentRepository;
    private final TeacherRepository teacherRepository;
    private final PasswordEncoder passwordEncoder;
    private final OperationLogRepository logRepository;
    private final SecureRandom random = new SecureRandom();

    public PasswordResetService(SysUserRepository userRepository,
                                PasswordResetCodeRepository resetRepository,
                                StudentRepository studentRepository,
                                TeacherRepository teacherRepository,
                                PasswordEncoder passwordEncoder,
                                OperationLogRepository logRepository) {
        this.userRepository = userRepository;
        this.resetRepository = resetRepository;
        this.studentRepository = studentRepository;
        this.teacherRepository = teacherRepository;
        this.passwordEncoder = passwordEncoder;
        this.logRepository = logRepository;
    }

    /** 第一步：申请验证码 */
    @Transactional
    public Dtos.ForgotCodeResponse requestCode(String username) {
        if (!StringUtils.hasText(username)) {
            throw new BusinessException("请输入账号");
        }
        String uname = username.trim();
        SysUser user = userRepository.findByUsername(uname)
                .orElseThrow(() -> new BusinessException(404, "账号不存在，请检查账号是否输入正确"));
        if (user.getStatus() != null && user.getStatus() == 0) {
            throw new BusinessException(403, "该账号已被禁用，请联系管理员");
        }
        LocalDateTime now = LocalDateTime.now();
        String maskedPhone = maskPhone(phoneOf(user));

        // 60 秒内重复申请：直接返回上一条验证码（避免反复发短信/演示时刷验证码）
        PasswordResetCode latest = resetRepository.findTopByUsernameOrderByIdDesc(uname).orElse(null);
        if (latest != null && (latest.getUsed() == null || latest.getUsed() == 0)
                && latest.getExpiresAt() != null && latest.getExpiresAt().isAfter(now)
                && latest.getCreatedAt() != null && latest.getCreatedAt().isAfter(now.minusSeconds(RESEND_SECONDS))) {
            long wait = Math.max(1, RESEND_SECONDS - Duration.between(latest.getCreatedAt(), now).getSeconds());
            long left = Math.max(1, Duration.between(now, latest.getExpiresAt()).getSeconds());
            return new Dtos.ForgotCodeResponse(uname, maskedPhone, latest.getCode(),
                    (int) Math.min(left, CODE_EXPIRE_MINUTES * 60L), wait);
        }

        // 旧验证码全部作废
        for (PasswordResetCode old : resetRepository.findByUsername(uname)) {
            if (old.getUsed() == null || old.getUsed() == 0) {
                old.setUsed(1);
                resetRepository.save(old);
            }
        }

        PasswordResetCode rec = new PasswordResetCode();
        rec.setUsername(uname);
        rec.setCode(String.format("%06d", random.nextInt(1_000_000)));
        rec.setExpiresAt(now.plusMinutes(CODE_EXPIRE_MINUTES));
        rec.setUsed(0);
        rec.setAttempts(0);
        rec.setCreatedAt(now);
        resetRepository.save(rec);

        return new Dtos.ForgotCodeResponse(uname, maskedPhone, rec.getCode(),
                CODE_EXPIRE_MINUTES * 60, RESEND_SECONDS);
    }

    /** 第二步：验证码 + 新密码重置 */
    @Transactional
    public String reset(Dtos.ResetPasswordRequest req) {
        if (req == null || !StringUtils.hasText(req.username())
                || !StringUtils.hasText(req.code()) || !StringUtils.hasText(req.newPassword())) {
            throw new BusinessException("请填写账号、验证码与新密码");
        }
        String uname = req.username().trim();
        SysUser user = userRepository.findByUsername(uname)
                .orElseThrow(() -> new BusinessException("账号不存在：" + uname));
        if (user.getStatus() != null && user.getStatus() == 0) {
            throw new BusinessException(403, "该账号已被禁用，请联系管理员");
        }

        String newPwd = req.newPassword().trim();
        if (newPwd.length() < 8) {
            throw new BusinessException("新密码至少 8 位");
        }
        if (!newPwd.matches(".*[A-Za-z].*") || !newPwd.matches(".*\\d.*")) {
            throw new BusinessException("新密码必须同时包含字母和数字");
        }
        if (INITIAL_PASSWORD.equals(newPwd)) {
            throw new BusinessException("新密码不能使用初始密码 123456");
        }
        if (passwordEncoder.matches(newPwd, user.getPassword())) {
            throw new BusinessException("新密码不能与原密码相同");
        }

        LocalDateTime now = LocalDateTime.now();
        PasswordResetCode rec = resetRepository.findTopByUsernameOrderByIdDesc(uname).orElse(null);
        if (rec == null || rec.getUsed() != null && rec.getUsed() == 1) {
            throw new BusinessException("请先获取验证码");
        }
        if (rec.getExpiresAt() == null || rec.getExpiresAt().isBefore(now)) {
            throw new BusinessException("验证码已过期，请重新获取");
        }
        int attempts = rec.getAttempts() == null ? 0 : rec.getAttempts();
        if (attempts >= MAX_ATTEMPTS) {
            throw new BusinessException("验证码错误次数过多，请重新获取验证码");
        }
        String inputCode = req.code().trim();
        if (!rec.getCode().equals(inputCode)) {
            rec.setAttempts(attempts + 1);
            resetRepository.save(rec);
            int left = MAX_ATTEMPTS - (attempts + 1);
            if (left <= 0) {
                throw new BusinessException("验证码错误次数过多，请重新获取验证码");
            }
            throw new BusinessException("验证码不正确，还可尝试 " + left + " 次");
        }

        // 重置密码：清除首登改密标记、失败/锁定状态；令牌版本 +1 让旧设备令牌立即失效
        user.setPassword(passwordEncoder.encode(newPwd));
        user.setMustChangePassword(0);
        user.setPasswordChangedAt(now);
        user.setTokenVersion((user.getTokenVersion() == null ? 0 : user.getTokenVersion()) + 1);
        user.setFailCount(0);
        user.setLockUntil(null);
        userRepository.save(user);

        rec.setUsed(1);
        resetRepository.save(rec);
        for (PasswordResetCode other : resetRepository.findByUsername(uname)) {
            if (other.getId() != null && !other.getId().equals(rec.getId())
                    && (other.getUsed() == null || other.getUsed() == 0)) {
                other.setUsed(1);
                resetRepository.save(other);
            }
        }

        OperationLog log = new OperationLog();
        log.setUsername(uname);
        log.setAction("找回密码");
        log.setDetail("通过验证码重置密码");
        logRepository.save(log);

        return "密码已重置，请使用新密码登录";
    }

    private String phoneOf(SysUser u) {
        try {
            if (u.getTeacherId() != null) {
                return teacherRepository.findById(u.getTeacherId()).map(Teacher::getPhone).orElse(null);
            }
            if ("STUDENT".equals(u.getRoleCode())) {
                return studentRepository.findByStudentNo(u.getUsername()).map(Student::getPhone).orElse(null);
            }
        } catch (Exception ignored) {
            // 手机号只用于页面提示，取不到不影响找回密码
        }
        return null;
    }

    private static String maskPhone(String phone) {
        if (!StringUtils.hasText(phone)) {
            return null;
        }
        String p = phone.trim();
        if (p.length() < 7) {
            return "****";
        }
        return p.substring(0, 3) + "****" + p.substring(p.length() - 4);
    }
}
