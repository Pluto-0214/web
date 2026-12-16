package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.TeacherService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

/** 教师管理接口（教务 / 系统管理员使用）。 */
@RestController
@RequestMapping("/api/teachers")
@Tag(name = "教师管理", description = "教师列表、新增、启停用、重置密码")
public class TeacherController {

    private final TeacherService teacherService;

    public TeacherController(TeacherService teacherService) {
        this.teacherService = teacherService;
    }

    @GetMapping("/page")
    @PreAuthorize("hasAuthority('teacher:manage')")
    @Operation(summary = "教师分页", description = "type 可选 COURSE（任课老师）/ COUNSELOR（辅导员）")
    public ApiResponse<PageResult<Dtos.TeacherRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) String type) {
        return ApiResponse.ok(teacherService.page(page, size, keyword, type));
    }

    @PostMapping
    @PreAuthorize("hasAuthority('teacher:manage')")
    @Operation(summary = "新增教师", description = "工号按 142800001 起自动顺延，同时创建登录账号")
    public ApiResponse<Dtos.TeacherRow> create(@RequestBody Dtos.TeacherSave req) {
        return ApiResponse.ok("已新增教师并生成账号", teacherService.create(req));
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasAuthority('teacher:manage')")
    @Operation(summary = "删除教师", description = "仅允许无任课、无带班、无审批记录的教师；否则请用停用")
    public ApiResponse<Void> delete(@PathVariable Long id) {
        teacherService.delete(id);
        return ApiResponse.ok("教师及其账号已删除", null);
    }

    @PutMapping("/{id}/status")
    @PreAuthorize("hasAuthority('teacher:manage')")
    @Operation(summary = "启用 / 停用教师")
    public ApiResponse<Void> toggle(@PathVariable Long id) {
        teacherService.toggleStatus(id);
        return ApiResponse.ok("状态已切换", null);
    }

    @GetMapping("/{id}/classes")
    @PreAuthorize("hasAuthority('teacher:manage')")
    @Operation(summary = "辅导员管理班级：全部班级与勾选状态")
    public ApiResponse<java.util.List<Dtos.CounselorClassRow>> classes(@PathVariable Long id) {
        return ApiResponse.ok(teacherService.counselorClasses(id));
    }

    @PutMapping("/{id}/classes")
    @PreAuthorize("hasAuthority('teacher:manage')")
    @Operation(summary = "指定辅导员管理班级", description = "一个班级只保留一位辅导员；未勾选的班级解除该辅导员的管理")
    public ApiResponse<Void> assignClasses(@PathVariable Long id, @RequestBody Dtos.ClassAssignRequest req) {
        teacherService.assignClasses(id, req);
        return ApiResponse.ok("管理班级已更新", null);
    }

    @PostMapping("/{id}/reset-password")
    @PreAuthorize("hasAuthority('teacher:manage')")
    @Operation(summary = "重置教师密码", description = "重置为 123456，并要求下次登录修改")
    public ApiResponse<Void> resetPassword(@PathVariable Long id) {
        teacherService.resetPassword(id);
        return ApiResponse.ok("已重置为 123456", null);
    }
}
