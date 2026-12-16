package com.yunorange.edu.service;

import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

/**
 * 简化版 RBAC：角色 → 权限码。
 *
 * <p>角色共 5 类：系统管理员、教务管理员、任课老师、辅导员、学生。
 * 任课老师与辅导员虽然都是「老师」，但权限差别很大，所以拆成两个角色：</p>
 * <ul>
 *   <li>任课老师：只能录入自己课程的成绩，看不到学生档案与联系方式；</li>
 *   <li>辅导员：能看本班学生档案与成绩，并审核本班学生的异动申请。</li>
 * </ul>
 *
 * <p>权限码同时用于两处：后端 {@code @PreAuthorize} 接口级拦截，前端菜单与按钮显隐。</p>
 */
@Component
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

    private static final Map<String, List<String>> ROLE_PERMISSIONS = Map.of(
            "ADMIN", List.of(DASHBOARD_VIEW, STUDENT_VIEW, STUDENT_EDIT, CHANGE_VIEW, CHANGE_AUDIT,
                    CHANGE_ARCHIVE, GRADUATION_AUDIT, WARNING_VIEW, USER_MANAGE, TEACHER_MANAGE,
                    SCORE_VIEW, NOTICE_VIEW, LOG_VIEW, SETTING_MANAGE),
            "AFFAIRS", List.of(DASHBOARD_VIEW, STUDENT_VIEW, STUDENT_EDIT, CHANGE_VIEW, CHANGE_AUDIT,
                    CHANGE_ARCHIVE, GRADUATION_AUDIT, WARNING_VIEW, TEACHER_MANAGE, SCORE_VIEW, NOTICE_VIEW,
                    LOG_VIEW),
            "TEACHER", List.of(SCORE_ENTRY, NOTICE_VIEW),
            "COUNSELOR", List.of(DASHBOARD_VIEW, STUDENT_VIEW, SCORE_VIEW, CHANGE_VIEW,
                    CHANGE_TEACHER_AUDIT, WARNING_VIEW, NOTICE_VIEW),
            "STUDENT", List.of(STUDENT_SELF, CHANGE_APPLY, NOTICE_VIEW)
    );

    private static final Map<String, String> ROLE_NAMES = Map.of(
            "ADMIN", "系统管理员",
            "AFFAIRS", "教务管理员",
            "TEACHER", "任课老师",
            "COUNSELOR", "辅导员",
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
