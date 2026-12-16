package com.yunorange.edu.domain;

import jakarta.persistence.*;

/** 角色-权限关系表（RBAC 三表之一）。 */
@Entity
@Table(name = "sys_role_permission")
public class SysRolePermission {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "role_code", nullable = false, length = 20)
    private String roleCode;

    @Column(name = "perm_code", nullable = false, length = 40)
    private String permCode;

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public String getRoleCode() { return roleCode; }
    public void setRoleCode(String roleCode) { this.roleCode = roleCode; }
    public String getPermCode() { return permCode; }
    public void setPermCode(String permCode) { this.permCode = permCode; }
}
