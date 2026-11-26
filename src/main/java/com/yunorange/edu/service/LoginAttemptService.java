package com.yunorange.edu.service;

import com.yunorange.edu.domain.SysUser;
import com.yunorange.edu.repository.SysUserRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;

/**
 * 登录失败计数服务。
 *
 * <p>单独抽一个 Bean 的原因：{@link AuthService#login} 失败时会抛业务异常，
 * 外层事务随之回滚——如果失败计数写在同一事务里，就会被一起回滚掉，
 * 表现为「连续输错五次仍然提示还可尝试 4 次」。</p>
 *
 * <p>这里用 {@link Propagation#REQUIRES_NEW} 开一个独立事务：外层回滚不影响它，
 * 计数与锁定时间才能真正落库。这是 Spring 事务传播最典型的一个应用场景。</p>
 */
@Service
public class LoginAttemptService {

    /** 连续失败达到该次数即锁定 */
    static final int MAX_FAIL = 5;
    /** 锁定时长（分钟） */
    static final int LOCK_MINUTES = 10;

    private final SysUserRepository userRepository;

    public LoginAttemptService(SysUserRepository userRepository) {
        this.userRepository = userRepository;
    }

    /** 记录一次失败，返回剩余可尝试次数；锁定后 remaining 为 0 */
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public Attempt recordFailure(Long userId) {
        SysUser user = userRepository.findById(userId)
                .orElseThrow(() -> new IllegalStateException("用户不存在：" + userId));
        int fail = (user.getFailCount() == null ? 0 : user.getFailCount()) + 1;
        if (fail >= MAX_FAIL) {
            user.setFailCount(0);
            user.setLockUntil(LocalDateTime.now().plusMinutes(LOCK_MINUTES));
            userRepository.save(user);
            return new Attempt(0, true);
        }
        user.setFailCount(fail);
        userRepository.save(user);
        return new Attempt(MAX_FAIL - fail, false);
    }

    /** 登录成功后清零（同样独立事务，避免被外层逻辑影响） */
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void reset(Long userId) {
        userRepository.findById(userId).ifPresent(u -> {
            u.setFailCount(0);
            u.setLockUntil(null);
            userRepository.save(u);
        });
    }

    /** 一次失败的结果：还能试几次 / 是否已被锁定 */
    public record Attempt(int remaining, boolean locked) {
    }
}
