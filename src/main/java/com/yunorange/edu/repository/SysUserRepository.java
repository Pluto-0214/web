package com.yunorange.edu.repository;

import com.yunorange.edu.domain.SysUser;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

/** 用户仓储：Spring Data JPA 自动实现，方法名即查询语义。 */
public interface SysUserRepository extends JpaRepository<SysUser, Long> {

    /** 按登录账号查用户，等价于 select * from sys_user where username = ? */
    Optional<SysUser> findByUsername(String username);
}
