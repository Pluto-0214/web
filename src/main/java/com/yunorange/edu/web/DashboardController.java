package com.yunorange.edu.web;

import io.swagger.v3.oas.annotations.tags.Tag;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.DashboardService;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** 驾驶舱接口（API-13）：一次请求返回 KPI 与 5 组图表数据。 */
@RestController
@RequestMapping("/api/dashboard")
@Tag(name = "统计分析", description = "统计分析相关接口")
public class DashboardController {

    private final DashboardService dashboardService;

    public DashboardController(DashboardService dashboardService) {
        this.dashboardService = dashboardService;
    }

    @GetMapping("/summary")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS','TEACHER')")
    public ApiResponse<Dtos.DashboardData> summary() {
        return ApiResponse.ok(dashboardService.summary());
    }
}
