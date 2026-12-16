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
        if ("ADMIN".equals(u.getRoleCode())) {
            return null;
        }
        return u.getDeptId();
    }
}
