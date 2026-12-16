package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.SettingService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/** 系统规则配置接口（预警阈值）。 */
@RestController
@RequestMapping("/api/settings")
@Tag(name = "系统设置", description = "预警规则等可配置阈值")
public class SettingController {

    private final SettingService settingService;

    public SettingController(SettingService settingService) {
        this.settingService = settingService;
    }

    @GetMapping
    @PreAuthorize("hasAuthority('setting:manage')")
    @Operation(summary = "查看系统配置")
    public ApiResponse<List<Dtos.SettingRow>> all() {
        return ApiResponse.ok(settingService.all());
    }

    @PutMapping
    @PreAuthorize("hasAuthority('setting:manage')")
    @Operation(summary = "保存系统配置", description = "只允许 warning.fail-count 与 warning.credit-gap")
    public ApiResponse<Void> update(@RequestBody Map<String, String> values) {
        settingService.update(values);
        return ApiResponse.ok("配置已保存", null);
    }
}
