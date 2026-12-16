package com.yunorange.edu.repository;

import com.yunorange.edu.domain.SysRolePermission;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface SysRolePermissionRepository extends JpaRepository<SysRolePermission, Long> {

    List<SysRolePermission> findByRoleCode(String roleCode);

    void deleteByRoleCode(String roleCode);
}
