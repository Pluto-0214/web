package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.domain.SysUser;
import com.yunorange.edu.repository.SysUserRepository;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;

/**
 * 当前登录用户上下文。
 *
 * <p>JwtAuthFilter 只把用户名放进 SecurityContext，业务里需要用户 id、角色、
 * 关联的教师 id 时统一从这里取，避免每个 Service 重复查账号。</p>
 */
@Component
public class CurrentUser {

    private final SysUserRepository userRepository;

    public CurrentUser(SysUserRepository userRepository) {
        this.userRepository = userRepository;
    }

    public SysUser get() {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        if (auth == null || auth.getName() == null || "anonymousUser".equals(auth.getName())) {
            throw new BusinessException(401, "未登录");
        }
        return userRepository.findByUsername(auth.getName())
                .orElseThrow(() -> new BusinessException(401, "账号不存在"));
    }

    public Long id() {
        return get().getId();
    }

    public String role() {
        return get().getRoleCode();
    }

    public boolean isAdminOrAffairs() {
        String r = role();
        return "ADMIN".equals(r) || "AFFAIRS".equals(r);
    }

    public Long teacherId() {
        SysUser user = get();
        if (user.getTeacherId() == null) {
            throw new BusinessException(403, "当前账号未关联教师信息");
        }
        return user.getTeacherId();
    }
}
