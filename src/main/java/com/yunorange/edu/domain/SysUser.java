package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/**
 * 用户表（登录账号）。
 * <p>role_code 就是简化版 RBAC 的「角色」：ADMIN 系统管理员、AFFAIRS 教务管理员、
 * TEACHER 教师、STUDENT 学生。权限码与角色的映射写在 PermissionService 里，
 * 后续要升级成「用户-角色-权限」三张表时，只需要替换那一个类。</p>
 */
@Entity
@Table(name = "sys_user")
@Getter
@Setter
@NoArgsConstructor
public class SysUser {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 50)
    private String username;

    /** BCrypt 摘要，长度 60，字段留 100 给未来换算法 */
    @Column(nullable = false, length = 100)
    private String password;

    /** 最近一次修改/设置密码的时间（密码有效期从这里算） */
    @Column(name = "password_changed_at")
    private java.time.LocalDateTime passwordChangedAt;

    /** 令牌版本：改密后 +1，使旧令牌立即失效 */
    @Column(name = "token_version", nullable = false)
    private Integer tokenVersion = 0;

    @Column(name = "real_name", nullable = false, length = 50)
    private String realName;

    /** ADMIN / AFFAIRS / TEACHER（任课）/ COUNSELOR（辅导员）/ STUDENT */
    @Column(name = "role_code", nullable = false, length = 20)
    private String roleCode;

    /** 1 表示首次登录必须先改密码（学生与教师账号初始为 1，完成注册后置 0） */
    @Column(name = "must_change_password", nullable = false)
    private Integer mustChangePassword = 0;

    /** 教师账号关联的 teacher.id，学生/管理员为 null */
    @Column(name = "teacher_id")
    private Long teacherId;

    /** 所属院系：非空且不是管理员时，该账号只能看本院数据 */
    @Column(name = "dept_id")
    private Long deptId;

    /** 1 启用，0 禁用 */
    @Column(nullable = false)
    private Integer status = 1;

    /** 连续登录失败次数，达到 5 次触发锁定 */
    @Column(name = "fail_count", nullable = false)
    private Integer failCount = 0;

    /** 锁定截止时间，为空表示未锁定 */
    @Column(name = "lock_until")
    private LocalDateTime lockUntil;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
