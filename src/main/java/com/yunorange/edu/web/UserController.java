package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.UserService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

/** 用户与角色管理接口（AUTH-03），仅系统管理员可用。 */
@RestController
@RequestMapping("/api/users")
@Tag(name = "用户管理", description = "账号、角色、启停用、重置密码")
public class UserController {

    private final UserService userService;

    public UserController(UserService userService) {
        this.userService = userService;
    }

    @GetMapping("/page")
    @PreAuthorize("hasAuthority('user:manage')")
    @Operation(summary = "账号分页查询", description = "支持账号/姓名关键字与角色筛选")
    public ApiResponse<PageResult<Dtos.UserRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) String roleCode) {
        return ApiResponse.ok(userService.page(page, size, keyword, roleCode));
    }

    @PostMapping
    @PreAuthorize("hasAuthority('user:manage')")
    @Operation(summary = "新增用户账号")
    public ApiResponse<Dtos.UserRow> create(@RequestBody Dtos.UserCreate req) {
        return ApiResponse.ok("已新增账号（初始密码 123456）", userService.create(req));
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasAuthority('user:manage')")
    @Operation(summary = "删除用户账号", description = "学生/教师账号请从学籍/教师管理中处理")
    public ApiResponse<Void> delete(@PathVariable Long id) {
        userService.delete(id);
        return ApiResponse.ok("账号已删除", null);
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasAuthority('user:manage')")
    @Operation(summary = "修改角色或启停用")
    public ApiResponse<Dtos.UserRow> update(@PathVariable Long id, @RequestBody Dtos.UserUpdate req) {
        return ApiResponse.ok("已保存", userService.update(id, req));
    }

    @GetMapping("/{id}/counselor-classes")
    @PreAuthorize("hasAuthority('user:manage')")
    @Operation(summary = "辅导员管理班级：全部班级与勾选状态")
    public ApiResponse<java.util.List<Dtos.CounselorClassRow>> counselorClasses(@PathVariable Long id) {
        return ApiResponse.ok(userService.counselorClasses(id));
    }

    @PutMapping("/{id}/counselor-classes")
    @PreAuthorize("hasAuthority('user:manage')")
    @Operation(summary = "保存辅导员管理班级", description = "一个班级只保留一位辅导员；未勾选的班级解除本账号管理")
    public ApiResponse<Void> assignClasses(@PathVariable Long id, @RequestBody Dtos.ClassAssignRequest req) {
        userService.assignClasses(id, req);
        return ApiResponse.ok("管理班级已更新", null);
    }

    @PostMapping("/{id}/reset-password")
    @PreAuthorize("hasAuthority('user:manage')")
    @Operation(summary = "重置密码", description = "重置为初始密码 123456")
    public ApiResponse<Void> resetPassword(@PathVariable Long id) {
        userService.resetPassword(id);
        return ApiResponse.ok("已重置为 123456", null);
    }

    @PostMapping("/{id}/unlock")
    @PreAuthorize("hasAuthority('user:manage')")
    @Operation(summary = "解除账号锁定")
    public ApiResponse<Void> unlock(@PathVariable Long id) {
        userService.unlock(id);
        return ApiResponse.ok("已解除锁定", null);
    }
}
