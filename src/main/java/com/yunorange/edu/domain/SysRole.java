package com.yunorange.edu.domain;

import jakarta.persistence.*;

/** 角色表（RBAC 三表之一）。role_code 同时是登录账号里的角色标识。 */
@Entity
@Table(name = "sys_role")
public class SysRole {

    @Id
    @Column(name = "role_code", length = 20)
    private String roleCode;

    @Column(name = "role_name", nullable = false, length = 50)
    private String roleName;

    @Column(length = 255)
    private String description;

    public String getRoleCode() { return roleCode; }
    public void setRoleCode(String roleCode) { this.roleCode = roleCode; }
    public String getRoleName() { return roleName; }
    public void setRoleName(String roleName) { this.roleName = roleName; }
    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }
}
