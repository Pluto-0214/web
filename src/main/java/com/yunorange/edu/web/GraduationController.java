package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.domain.GraduationAppeal;
import com.yunorange.edu.service.GraduationService;
import org.springframework.security.access.prepost.PreAuthorize;
import io.swagger.v3.oas.annotations.Operation;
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
    @PreAuthorize("hasAuthority('graduation:audit')")
    public ApiResponse<Dtos.BatchResult> batch(@RequestParam Long majorId, @RequestParam Integer grade) {
        return ApiResponse.ok("预审完成", graduationService.batchAudit(majorId, grade));
    }

    @GetMapping("/my")
    @PreAuthorize("hasAuthority('student:self')")
    @Operation(summary = "我的毕业预审结果", description = "学生只能看自己的")
    public ApiResponse<java.util.List<Dtos.GraduationRow>> my() {
        return ApiResponse.ok(graduationService.myRows());
    }

    @PostMapping("/appeals")
    @PreAuthorize("hasAuthority('student:self')")
    @Operation(summary = "提交毕业预审申诉")
    public ApiResponse<Dtos.GraduationAppealRow> appeal(@RequestBody Dtos.GraduationAppealRequest req) {
        return ApiResponse.ok("申诉已提交，等待教务处回复", graduationService.submitAppeal(req));
    }

    @GetMapping("/appeals/my")
    @PreAuthorize("hasAuthority('student:self')")
    @Operation(summary = "我的申诉记录")
    public ApiResponse<java.util.List<Dtos.GraduationAppealRow>> myAppeals() {
        return ApiResponse.ok(graduationService.myAppeals());
    }

    @GetMapping("/appeals/page")
    @PreAuthorize("hasAuthority('graduation:audit')")
    @Operation(summary = "申诉处理分页")
    public ApiResponse<PageResult<Dtos.GraduationAppealRow>> appealPage(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String status) {
        return ApiResponse.ok(graduationService.appealPage(page, size, status));
    }

    @PostMapping("/appeals/{id}/handle")
    @PreAuthorize("hasAuthority('graduation:audit')")
    @Operation(summary = "处理申诉", description = "status：已受理 / 已驳回；必须填写回复")
    public ApiResponse<Void> handleAppeal(@PathVariable Long id,
                                         @RequestBody Dtos.AppealHandleRequest req,
                                         org.springframework.security.core.Authentication auth) {
        graduationService.handleAppeal(id, req, auth.getName());
        return ApiResponse.ok("已处理", null);
    }

    @GetMapping("/page")
    @PreAuthorize("hasAuthority('graduation:audit')")
    public ApiResponse<PageResult<Dtos.GraduationRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String result,
            @RequestParam(required = false) String keyword) {
        return ApiResponse.ok(graduationService.page(page, size, result, keyword));
    }
}
