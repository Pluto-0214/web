package com.yunorange.edu.service;

import com.yunorange.edu.domain.SysUser;
import org.springframework.stereotype.Component;

/**
 * 院系数据范围：账号设置了 dept_id 且不是系统管理员时，只允许看本院数据。
 * 返回 null 表示不限制。
 */
@Component
public class ScopeHelper {

    private final CurrentUser currentUser;

    public ScopeHelper(CurrentUser currentUser) {
        this.currentUser = currentUser;
    }

    public Long deptId() {
        SysUser u = currentUser.get();
        String role = u.getRoleCode();
        // 管理员看全部；辅导员的数据范围由「管理班级」决定、学生由「本人」决定，
        // 不能用院系字段再限制（否则跨院系带班或转专业后学生会看不到自己的数据）。
        if ("ADMIN".equals(role) || "COUNSELOR".equals(role) || "STUDENT".equals(role)) {
            return null;
        }
        return u.getDeptId();
    }
}
