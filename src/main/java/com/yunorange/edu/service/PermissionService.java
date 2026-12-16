package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.domain.SysPermission;
import com.yunorange.edu.domain.SysRole;
import com.yunorange.edu.domain.SysRolePermission;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.SysPermissionRepository;
import com.yunorange.edu.repository.SysRolePermissionRepository;
import com.yunorange.edu.repository.SysRoleRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * RBAC：角色 → 权限码。
 *
 * <p>第 4 批起改为「角色表 / 权限表 / 角色权限表」三张表驱动：
 * 管理员在「角色权限」页勾选保存后，调用 {@link #reload()} 刷新内存缓存，
 * 之后新登录的用户会拿到新的权限码；已有的旧登录用户需要重新登录或刷新资料才生效
 * （前端每次进入页面都会用 /auth/me 刷新权限）。</p>
 */
@Service
public class PermissionService {

    public static final String DASHBOARD_VIEW = "dashboard:view";
    public static final String STUDENT_VIEW = "student:view";
    public static final String STUDENT_EDIT = "student:edit";
    public static final String STUDENT_SELF = "student:self";
    public static final String CHANGE_VIEW = "change:view";
    public static final String CHANGE_APPLY = "change:apply";
    public static final String CHANGE_TEACHER_AUDIT = "change:teacher_audit";
    public static final String CHANGE_AUDIT = "change:audit";
    public static final String CHANGE_ARCHIVE = "change:archive";
    public static final String GRADUATION_AUDIT = "graduation:audit";
    public static final String WARNING_VIEW = "warning:view";
    public static final String USER_MANAGE = "user:manage";
    public static final String TEACHER_MANAGE = "teacher:manage";
    public static final String SCORE_ENTRY = "score:entry";
    public static final String SCORE_VIEW = "score:view";
    public static final String NOTICE_VIEW = "notice:view";
    public static final String LOG_VIEW = "log:view";
    public static final String SETTING_MANAGE = "setting:manage";
    public static final String ROLE_MANAGE = "role:manage";

    private final SysRoleRepository roleRepository;
    private final SysPermissionRepository permissionRepository;
    private final SysRolePermissionRepository rolePermissionRepository;

    /** 权限缓存：roleCode → permCodes；roleCode → roleName */
    private volatile Map<String, List<String>> permissionCache = Map.of();
    private volatile Map<String, String> roleNameCache = Map.of();

    public PermissionService(SysRoleRepository roleRepository,
                             SysPermissionRepository permissionRepository,
                             SysRolePermissionRepository rolePermissionRepository) {
        this.roleRepository = roleRepository;
        this.permissionRepository = permissionRepository;
        this.rolePermissionRepository = rolePermissionRepository;
        reload();
    }

    public synchronized void reload() {
        Map<String, List<String>> perms = new LinkedHashMap<>();
        Map<String, String> names = new LinkedHashMap<>();
        for (SysRole r : roleRepository.findAll()) {
            perms.put(r.getRoleCode(), new ArrayList<>());
            names.put(r.getRoleCode(), r.getRoleName());
        }
        for (SysRolePermission rp : rolePermissionRepository.findAll()) {
            perms.computeIfAbsent(rp.getRoleCode(), k -> new ArrayList<>()).add(rp.getPermCode());
        }
        this.permissionCache = perms;
        this.roleNameCache = names;
    }

    public List<String> permissionsOf(String roleCode) {
        return permissionCache.getOrDefault(roleCode, List.of());
    }

    public String roleName(String roleCode) {
        return roleNameCache.getOrDefault(roleCode, roleCode);
    }

    public boolean has(String roleCode, String permission) {
        return permissionsOf(roleCode).contains(permission);
    }

    public List<String> roleCodes() {
        return new ArrayList<>(permissionCache.keySet());
    }

    /* ==================== 管理端：查看与配置 ==================== */

    @Transactional(readOnly = true)
    public List<Dtos.RoleRow> roles() {
        List<Dtos.RoleRow> rows = new ArrayList<>();
        for (SysRole r : roleRepository.findAll()) {
            rows.add(new Dtos.RoleRow(r.getRoleCode(), r.getRoleName(), r.getDescription(),
                    permissionsOf(r.getRoleCode())));
        }
        return rows;
    }

    @Transactional(readOnly = true)
    public List<Dtos.PermissionRow> permissions() {
        return permissionRepository.findAll().stream()
                .map(p -> new Dtos.PermissionRow(p.getPermCode(), p.getPermName(), p.getModule()))
                .toList();
    }

    /** 覆盖某个角色的权限集合 */
    @Transactional
    public void updateRolePermissions(String roleCode, List<String> permCodes) {
        SysRole role = roleRepository.findById(roleCode)
                .orElseThrow(() -> new BusinessException("角色不存在：" + roleCode));
        if ("ADMIN".equals(roleCode) && (permCodes == null || !permCodes.contains(ROLE_MANAGE))) {
            throw new BusinessException(409, "系统管理员必须保留「角色权限」权限，否则将无法再进入该页面");
        }
        if (permCodes == null) {
            permCodes = List.of();
        }
        for (String code : permCodes) {
            if (permissionRepository.findById(code).isEmpty()) {
                throw new BusinessException("权限码不存在：" + code);
            }
        }
        rolePermissionRepository.deleteByRoleCode(roleCode);
        // 先落库删除，再插新行，避免唯一键 uk_rp 冲突
        rolePermissionRepository.flush();
        List<SysRolePermission> list = new ArrayList<>();
        for (String code : new java.util.LinkedHashSet<>(permCodes)) {
            SysRolePermission rp = new SysRolePermission();
            rp.setRoleCode(role.getRoleCode());
            rp.setPermCode(code);
            list.add(rp);
        }
        rolePermissionRepository.saveAll(list);
        reload();
    }
}
