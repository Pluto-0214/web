package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.PermissionService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/** 角色与权限配置接口（RBAC 三表管理，仅管理员）。 */
@RestController
@RequestMapping("/api/roles")
@Tag(name = "角色权限", description = "角色表、权限表与角色权限配置")
public class RoleController {

    private final PermissionService permissionService;

    public RoleController(PermissionService permissionService) {
        this.permissionService = permissionService;
    }

    @GetMapping
    @PreAuthorize("hasAuthority('role:manage')")
    @Operation(summary = "角色及其权限")
    public ApiResponse<List<Dtos.RoleRow>> roles() {
        return ApiResponse.ok(permissionService.roles());
    }

    @GetMapping("/permissions")
    @PreAuthorize("hasAuthority('role:manage')")
    @Operation(summary = "全部权限码")
    public ApiResponse<List<Dtos.PermissionRow>> permissions() {
        return ApiResponse.ok(permissionService.permissions());
    }

    @PutMapping("/{roleCode}/permissions")
    @PreAuthorize("hasAuthority('role:manage')")
    @Operation(summary = "保存角色权限", description = "body：{codes:[...]}，覆盖该角色全部权限")
    public ApiResponse<Void> update(@PathVariable String roleCode, @RequestBody Map<String, List<String>> body) {
        permissionService.updateRolePermissions(roleCode, body.getOrDefault("codes", List.of()));
        return ApiResponse.ok("权限已更新（用户重新登录或刷新后生效）", null);
    }
}
