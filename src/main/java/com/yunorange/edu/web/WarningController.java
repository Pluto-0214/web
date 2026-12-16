package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.WarningService;
import org.springframework.security.access.prepost.PreAuthorize;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.*;

/** 学业预警接口（API-12）。 */
@RestController
@RequestMapping("/api/warnings")
@Tag(name = "学业预警", description = "学业预警相关接口")
public class WarningController {

    private final WarningService warningService;

    public WarningController(WarningService warningService) {
        this.warningService = warningService;
    }

    @GetMapping("/page")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS','TEACHER')")
    public ApiResponse<PageResult<Dtos.WarningRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String type) {
        return ApiResponse.ok(warningService.page(page, size, status, type));
    }

    /** 按规则重新生成某学期预警，返回新增条数 */
    @PostMapping("/generate")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Integer> generate(@RequestParam String semester) {
        int created = warningService.generate(semester);
        return ApiResponse.ok("已生成 " + created + " 条预警", created);
    }

    @PostMapping("/{id}/handle")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Void> handle(@PathVariable Long id,
                                    @RequestParam(required = false) String note,
                                    org.springframework.security.core.Authentication auth) {
        warningService.handle(id, auth.getName(), note);
        return ApiResponse.ok("已标记为处理", null);
    }
}
