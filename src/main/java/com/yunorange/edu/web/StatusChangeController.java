package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.StatusChangeService;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.*;

/**
 * 学籍异动审批接口（API-06 ～ API-09）—— 状态机的对外入口。
 *
 * <p>四个动作分别对应状态机的四条边：</p>
 * <pre>
 *   POST /api/status-changes              创建草稿（DRAFT）
 *   POST /api/status-changes/{id}/submit  提交审批（DRAFT → PENDING）
 *   POST /api/status-changes/{id}/audit   审核（PENDING → APPROVED / REJECTED）
 *   POST /api/status-changes/{id}/archive 归档（APPROVED → ARCHIVED）
 * </pre>
 */
@RestController
@RequestMapping("/api/status-changes")
@Tag(name = "异动审批", description = "异动审批相关接口")
public class StatusChangeController {

    private final StatusChangeService service;

    public StatusChangeController(StatusChangeService service) {
        this.service = service;
    }

    @GetMapping("/page")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<PageResult<Dtos.StatusChangeRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String changeType,
            @RequestParam(required = false) String keyword) {
        return ApiResponse.ok(service.page(page, size, status, changeType, keyword));
    }

    @PostMapping
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Dtos.StatusChangeRow> apply(@RequestBody Dtos.StatusChangeApply req) {
        return ApiResponse.ok("已保存为草稿", service.apply(req));
    }

    /** 单条详情（含最新 version，供审核弹窗使用） */
    @GetMapping("/{id}")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Dtos.StatusChangeRow> detail(@PathVariable Long id) {
        return ApiResponse.ok(service.detail(id));
    }

    @PostMapping("/{id}/submit")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Dtos.StatusChangeRow> submit(@PathVariable Long id) {
        return ApiResponse.ok("已提交审批", service.submit(id));
    }

    @PostMapping("/{id}/audit")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Dtos.StatusChangeRow> audit(@PathVariable Long id,
                                                   @RequestBody Dtos.AuditRequest req,
                                                   Authentication auth) {
        // 审核人取当前登录账号的真实姓名，由后端决定，前端传什么都不能改
        String auditor = auth.getName();
        return ApiResponse.ok("审核完成", service.audit(id, req, auditor));
    }

    @PostMapping("/{id}/archive")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Dtos.StatusChangeRow> archive(@PathVariable Long id) {
        return ApiResponse.ok("已归档", service.archive(id));
    }
}
