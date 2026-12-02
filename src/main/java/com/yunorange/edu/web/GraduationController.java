package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.GraduationService;
import org.springframework.security.access.prepost.PreAuthorize;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.*;

/** 毕业审核接口（API-10 / API-11）。 */
@RestController
@RequestMapping("/api/graduation")
@Tag(name = "毕业审核", description = "毕业审核相关接口")
public class GraduationController {

    private final GraduationService graduationService;

    public GraduationController(GraduationService graduationService) {
        this.graduationService = graduationService;
    }

    /** 按专业 + 年级批量预审，返回通过/不通过人数 */
    @PostMapping("/audit/batch")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Dtos.BatchResult> batch(@RequestParam Long majorId, @RequestParam Integer grade) {
        return ApiResponse.ok("预审完成", graduationService.batchAudit(majorId, grade));
    }

    @GetMapping("/page")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<PageResult<Dtos.GraduationRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String result,
            @RequestParam(required = false) String keyword) {
        return ApiResponse.ok(graduationService.page(page, size, result, keyword));
    }
}
