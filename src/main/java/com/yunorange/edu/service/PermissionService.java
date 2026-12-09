package com.yunorange.edu.service;

import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

/**
 * 简化版 RBAC：角色 → 权限码。
 *
 * <p>生产项目通常是「用户表 / 角色表 / 权限表 / 用户角色表 / 角色权限表」五张表，
 * 课程项目里角色是固定的 4 类，用一张常量表更直观，也更容易讲清楚。</p>
 *
 * <p>权限码同时用于两处：</p>
 * <ul>
 *   <li>后端：Controller 上 {@code @PreAuthorize("hasRole('AFFAIRS')")} 做接口级拦截；</li>
 *   <li>前端：登录返回 permissions 数组，菜单和按钮按它显示/隐藏，避免「学生点进教务按钮」的尴尬。</li>
 * </ul>
 */
@Component
public class PermissionService {

    public static final String DASHBOARD_VIEW = "dashboard:view";
    public static final String STUDENT_VIEW = "student:view";
    public static final String STUDENT_EDIT = "student:edit";
    public static final String STUDENT_SELF = "student:self";
    public static final String CHANGE_VIEW = "change:view";
    public static final String CHANGE_APPLY = "change:apply";
    public static final String CHANGE_AUDIT = "change:audit";
    public static final String GRADUATION_AUDIT = "graduation:audit";
    public static final String WARNING_VIEW = "warning:view";
    public static final String USER_MANAGE = "user:manage";

    private static final Map<String, List<String>> ROLE_PERMISSIONS = Map.of(
            "ADMIN", List.of(DASHBOARD_VIEW, STUDENT_VIEW, STUDENT_EDIT, CHANGE_VIEW,
                    CHANGE_AUDIT, GRADUATION_AUDIT, WARNING_VIEW, USER_MANAGE),
            "AFFAIRS", List.of(DASHBOARD_VIEW, STUDENT_VIEW, STUDENT_EDIT, CHANGE_VIEW,
                    CHANGE_AUDIT, GRADUATION_AUDIT, WARNING_VIEW),
            "TEACHER", List.of(DASHBOARD_VIEW, STUDENT_VIEW, WARNING_VIEW),
            "STUDENT", List.of(DASHBOARD_VIEW, STUDENT_SELF, CHANGE_APPLY)
    );

    private static final Map<String, String> ROLE_NAMES = Map.of(
            "ADMIN", "系统管理员",
            "AFFAIRS", "教务管理员",
            "TEACHER", "教师",
            "STUDENT", "学生"
    );

    public List<String> permissionsOf(String roleCode) {
        return ROLE_PERMISSIONS.getOrDefault(roleCode, List.of());
    }

    public String roleName(String roleCode) {
        return ROLE_NAMES.getOrDefault(roleCode, roleCode);
    }

    public boolean has(String roleCode, String permission) {
        return permissionsOf(roleCode).contains(permission);
    }
}
