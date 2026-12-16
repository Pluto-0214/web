package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.NotificationService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

/** 通知中心接口：学生接收申请结果与预警，教师接收申请与预警。 */
@RestController
@RequestMapping("/api/notifications")
@Tag(name = "通知中心", description = "站内通知列表与已读状态")
public class NotificationController {

    private final NotificationService notificationService;

    public NotificationController(NotificationService notificationService) {
        this.notificationService = notificationService;
    }

    @GetMapping("/my")
    @PreAuthorize("hasAuthority('notice:view')")
    @Operation(summary = "我的通知", description = "unreadOnly=true 只看未读")
    public ApiResponse<Dtos.NotificationSummary> my(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) Boolean unreadOnly) {
        return ApiResponse.ok(notificationService.my(page, size, unreadOnly));
    }

    @PostMapping("/{id}/read")
    @PreAuthorize("hasAuthority('notice:view')")
    @Operation(summary = "标记单条已读")
    public ApiResponse<Void> read(@PathVariable Long id) {
        notificationService.markRead(id);
        return ApiResponse.ok("已读", null);
    }

    @PostMapping("/read-all")
    @PreAuthorize("hasAuthority('notice:view')")
    @Operation(summary = "全部标记已读")
    public ApiResponse<Integer> readAll() {
        return ApiResponse.ok("已全部标记为已读", notificationService.markAllRead());
    }
}
