package com.yunorange.edu.domain;

import jakarta.persistence.*;

/** 权限表（RBAC 三表之一）：权限码 + 名称 + 所属模块。 */
@Entity
@Table(name = "sys_permission")
public class SysPermission {

    @Id
    @Column(name = "perm_code", length = 40)
    private String permCode;

    @Column(name = "perm_name", nullable = false, length = 60)
    private String permName;

    @Column(length = 30)
    private String module;

    public String getPermCode() { return permCode; }
    public void setPermCode(String permCode) { this.permCode = permCode; }
    public String getPermName() { return permName; }
    public void setPermName(String permName) { this.permName = permName; }
    public String getModule() { return module; }
    public void setModule(String module) { this.module = module; }
}
