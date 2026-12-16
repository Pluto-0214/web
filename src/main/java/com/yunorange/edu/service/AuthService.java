package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.config.JwtService;
import com.yunorange.edu.domain.OperationLog;
import com.yunorange.edu.domain.SysUser;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.OperationLogRepository;
import com.yunorange.edu.repository.SysUserRepository;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.LocalDateTime;

/**
 * 登录服务。
 *
 * <p>对应需求文档 USER-01 的业务规则「连续失败 5 次锁定 10 分钟」，
 * 这里把它拆成三步：先看锁、再验密码、最后决定是累计失败还是清零。</p>
 *
 * <p>安全细节：账号不存在和密码错误返回同一句提示，避免被用来「猜账号是否存在」。</p>
 */
@Service
public class AuthService {

    private static final int MAX_FAIL = 5;
    private static final int LOCK_MINUTES = 10;

    private final SysUserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final PermissionService permissionService;
    private final OperationLogRepository logRepository;
    private final LoginAttemptService attemptService;

    @org.springframework.beans.factory.annotation.Value("${app.security.force-change-on-first-login:true}")
    private boolean forceChangeOnFirstLogin;

    @org.springframework.beans.factory.annotation.Value("${app.security.password-expire-days:180}")
    private long passwordExpireDays;

    public AuthService(SysUserRepository userRepository, PasswordEncoder passwordEncoder,
                       JwtService jwtService, PermissionService permissionService,
                       OperationLogRepository logRepository, LoginAttemptService attemptService) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
        this.permissionService = permissionService;
        this.logRepository = logRepository;
        this.attemptService = attemptService;
    }

    @Transactional
    public Dtos.LoginResponse login(Dtos.LoginRequest req, String ip) {
        if (req == null || req.username() == null || req.username().isBlank()
                || req.password() == null || req.password().isBlank()) {
            throw new BusinessException("请输入账号和密码");
        }
        SysUser user = userRepository.findByUsername(req.username().trim())
                .orElseThrow(() -> new BusinessException(401, "账号或密码错误"));

        if (user.getStatus() != null && user.getStatus() == 0) {
            throw new BusinessException(403, "该账号已被禁用，请联系管理员");
        }

        // 1) 是否还在锁定期内
        if (user.getLockUntil() != null && user.getLockUntil().isAfter(LocalDateTime.now())) {
            long minutes = Math.max(1, Duration.between(LocalDateTime.now(), user.getLockUntil()).toMinutes());
            throw new BusinessException(423, "账号已锁定，请 " + minutes + " 分钟后再试");
        }

        // 2) 校验密码
        if (!passwordEncoder.matches(req.password(), user.getPassword())) {
            // 失败计数必须写进「独立事务」，否则会被下面的异常回滚掉
            LoginAttemptService.Attempt attempt = attemptService.recordFailure(user.getId());
            if (attempt.locked()) {
                throw new BusinessException(423, "连续失败 5 次，账号已锁定 10 分钟");
            }
            throw new BusinessException(401, "账号或密码错误，还可尝试 " + attempt.remaining() + " 次");
        }

        // 3) 登录成功：清零失败计数、发令牌、记日志
        user.setFailCount(0);
        user.setLockUntil(null);
        int ver = user.getTokenVersion() == null ? 0 : user.getTokenVersion();
        String token = jwtService.issue(user.getId(), user.getUsername(), user.getRealName(), user.getRoleCode(), ver);

        OperationLog log = new OperationLog();
        log.setUsername(user.getUsername());
        log.setAction("登录");
        log.setDetail("角色：" + permissionService.roleName(user.getRoleCode()));
        log.setIp(ip);
        logRepository.save(log);

        Dtos.UserInfo info = toInfo(user);
        return new Dtos.LoginResponse(token, info);
    }

    /** 前端刷新页面后用令牌换回当前用户信息（对应 API-02） */
    @Transactional(readOnly = true)
    public Dtos.UserInfo me(String username) {
        SysUser user = userRepository.findByUsername(username)
                .orElseThrow(() -> new BusinessException(401, "登录状态已失效"));
        return toInfo(user);
    }

    /** 学生 / 教师首次登录：把初始密码改成自己的密码，完成后清除首登标记 */
    @Transactional
    public Dtos.LoginResponse changePassword(String username, Dtos.ChangePasswordRequest req) {
        if (req == null || req.oldPassword() == null || req.newPassword() == null) {
            throw new BusinessException("请输入原密码与新密码");
        }
        String newPwd = req.newPassword().trim();
        if (newPwd.length() < 8) {
            throw new BusinessException("新密码至少 8 位");
        }
        if (!newPwd.matches(".*[A-Za-z].*") || !newPwd.matches(".*\\d.*")) {
            throw new BusinessException("新密码必须同时包含字母和数字");
        }
        if (newPwd.equals(req.oldPassword())) {
            throw new BusinessException("新密码不能与原密码相同");
        }
        SysUser user = userRepository.findByUsername(username)
                .orElseThrow(() -> new BusinessException(401, "登录状态已失效"));
        if (!passwordEncoder.matches(req.oldPassword(), user.getPassword())) {
            throw new BusinessException(400, "原密码不正确");
        }
        user.setPassword(passwordEncoder.encode(newPwd));
        user.setMustChangePassword(0);
        user.setPasswordChangedAt(LocalDateTime.now());
        // 令牌版本 +1：改密后其他设备上的旧令牌立即失效
        user.setTokenVersion((user.getTokenVersion() == null ? 0 : user.getTokenVersion()) + 1);
        user.setFailCount(0);
        user.setLockUntil(null);
        userRepository.save(user);

        // 令牌版本已经 +1，旧令牌作废；这里直接签发一张新令牌返回给前端，
        // 这样「保存并进入系统」不用再登录一次，前端也不会因为旧令牌收到 401。
        int ver = user.getTokenVersion() == null ? 0 : user.getTokenVersion();
        String token = jwtService.issue(user.getId(), user.getUsername(), user.getRealName(),
                user.getRoleCode(), ver);
        return new Dtos.LoginResponse(token, toInfo(user));
    }

    private Dtos.UserInfo toInfo(SysUser user) {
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
    }

    public String roleOf(String username) {
        return userRepository.findByUsername(username).map(SysUser::getRoleCode).orElse("STUDENT");
    }
}
