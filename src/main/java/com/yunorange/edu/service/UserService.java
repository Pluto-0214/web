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

    public UserService(SysUserRepository userRepository, PasswordEncoder passwordEncoder,
                       PermissionService permissionService) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.permissionService = permissionService;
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
            if (!ROLES.contains(req.roleCode())) {
                throw new BusinessException("角色只能是：" + String.join(" / ", ROLES));
            }
            user.setRoleCode(req.roleCode());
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

    private SysUser get(Long id) {
        return userRepository.findById(id)
                .orElseThrow(() -> new BusinessException("账号不存在：" + id));
    }

    private Dtos.UserRow toRow(SysUser u) {
        return new Dtos.UserRow(u.getId(), u.getUsername(), u.getRealName(), u.getRoleCode(),
                permissionService.roleName(u.getRoleCode()), u.getStatus(), u.getFailCount(),
                u.getLockUntil() == null ? null : TIME_FMT.format(u.getLockUntil()),
                u.getCreatedAt() == null ? null : TIME_FMT.format(u.getCreatedAt()));
    }
}
