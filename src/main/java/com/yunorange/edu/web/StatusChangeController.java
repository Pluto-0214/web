package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.StatusChangeService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

/**
 * 学籍异动审批接口 —— 三级审批链的对外入口。
 *
 * <pre>
 *   POST /api/status-changes                    学生创建草稿（DRAFT）
 *   POST /api/status-changes/{id}/submit        学生提交 → 待辅导员审核（PENDING_TEACHER）
 *   POST /api/status-changes/{id}/teacher-audit 辅导员审核 → 待院系教务终审 / 驳回
 *   POST /api/status-changes/{id}/audit         院系教务终审 → 通过 / 驳回
 *   POST /api/status-changes/{id}/archive       院系教务归档
 * </pre>
 */
@RestController
@RequestMapping("/api/status-changes")
@Tag(name = "异动审批", description = "学生申请 → 辅导员审核 → 院系教务终审 → 归档")
public class StatusChangeController {

    private final StatusChangeService service;

    public StatusChangeController(StatusChangeService service) {
        this.service = service;
    }

    @GetMapping("/page")
    @PreAuthorize("hasAnyAuthority('change:view','change:apply','change:teacher_audit','change:audit')")
    @Operation(summary = "异动分页", description = "学生只看自己的，辅导员只看本班，教务看全部")
    public ApiResponse<PageResult<Dtos.StatusChangeRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String changeType,
            @RequestParam(required = false) String keyword) {
        return ApiResponse.ok(service.page(page, size, status, changeType, keyword));
    }

    @PostMapping
    @PreAuthorize("hasAnyAuthority('change:apply','change:view')")
    @Operation(summary = "创建异动申请（草稿）")
    public ApiResponse<Dtos.StatusChangeRow> apply(@RequestBody Dtos.StatusChangeApply req) {
        return ApiResponse.ok("已保存为草稿", service.apply(req));
    }

    @GetMapping("/{id}")
    @PreAuthorize("hasAnyAuthority('change:view','change:apply','change:teacher_audit','change:audit')")
    @Operation(summary = "申请详情", description = "含最新 version，供审核弹窗使用")
    public ApiResponse<Dtos.StatusChangeRow> detail(@PathVariable Long id) {
        return ApiResponse.ok(service.detail(id));
    }

    @PostMapping("/{id}/submit")
    @PreAuthorize("hasAnyAuthority('change:apply','change:view')")
    @Operation(summary = "提交申请", description = "DRAFT → PENDING_TEACHER，并通知辅导员与院系教务")
    public ApiResponse<Dtos.StatusChangeRow> submit(@PathVariable Long id) {
        return ApiResponse.ok("已提交，等待辅导员审核", service.submit(id));
    }

    @PostMapping("/{id}/teacher-audit")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "辅导员审核", description = "PENDING_TEACHER → PENDING_AFFAIRS / REJECTED")
    public ApiResponse<Dtos.StatusChangeRow> teacherAudit(@PathVariable Long id,
                                                          @RequestBody Dtos.AuditRequest req,
                                                          Authentication auth) {
        return ApiResponse.ok("辅导员审核完成", service.teacherAudit(id, req, auth.getName()));
    }

    @PostMapping("/{id}/audit")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "院系教务终审", description = "PENDING_AFFAIRS → APPROVED / REJECTED，通过后回写学籍状态")
    public ApiResponse<Dtos.StatusChangeRow> audit(@PathVariable Long id,
                                                   @RequestBody Dtos.AuditRequest req,
                                                   Authentication auth) {
        // 审核人取当前登录账号，前端传什么都不能改
        return ApiResponse.ok("审核完成", service.audit(id, req, auth.getName()));
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasAnyAuthority('change:apply','change:view')")
    @Operation(summary = "修改异动草稿", description = "只能改自己的草稿（类型 / 申请原因）；审核中的申请需先撤回")
    public ApiResponse<Dtos.StatusChangeRow> update(@PathVariable Long id, @RequestBody Dtos.StatusChangeApply req) {
        return ApiResponse.ok("已保存修改", service.update(id, req));
    }

    @PostMapping("/{id}/withdraw")
    @PreAuthorize("hasAnyAuthority('change:apply','change:view')")
    @Operation(summary = "撤回申请", description = "待辅导员审核 → 回到草稿，可修改后重新提交")
    public ApiResponse<Dtos.StatusChangeRow> withdraw(@PathVariable Long id) {
        return ApiResponse.ok("已撤回到草稿", service.withdraw(id));
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasAnyAuthority('change:apply','change:view')")
    @Operation(summary = "删除草稿", description = "只有草稿状态可以删除")
    public ApiResponse<Void> delete(@PathVariable Long id) {
        service.deleteDraft(id);
        return ApiResponse.ok("草稿已删除", null);
    }

    @PostMapping("/{id}/archive")
    @PreAuthorize("hasAuthority('change:archive')")
    @Operation(summary = "归档")
    public ApiResponse<Dtos.StatusChangeRow> archive(@PathVariable Long id) {
        return ApiResponse.ok("已归档", service.archive(id));
    }
}
