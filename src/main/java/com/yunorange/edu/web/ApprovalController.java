package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.domain.ApprovalStage;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.ApprovalStageRepository;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/** 异动审批环节配置接口（管理员）。 */
@RestController
@RequestMapping("/api/approval")
@Tag(name = "审批流配置", description = "异动审批环节名称、可处理角色与是否启用")
public class ApprovalController {

    private final ApprovalStageRepository repository;

    public ApprovalController(ApprovalStageRepository repository) {
        this.repository = repository;
    }

    @GetMapping("/stages")
    @PreAuthorize("hasAuthority('setting:manage')")
    @Operation(summary = "审批环节列表")
    public ApiResponse<List<Dtos.ApprovalStageRow>> stages() {
        return ApiResponse.ok(repository.findAllByOrderBySeqAsc().stream().map(this::toRow).toList());
    }

    @PutMapping("/stages")
    @PreAuthorize("hasAuthority('setting:manage')")
    @Operation(summary = "保存审批环节", description = "可修改名称、参与角色与启用状态；AFFAIRS 环节不可停用")
    @Transactional
    public ApiResponse<Void> update(@RequestBody List<Dtos.ApprovalStageRow> rows) {
        if (rows == null || rows.isEmpty()) {
            throw new BusinessException("没有要保存的审批环节");
        }
        for (Dtos.ApprovalStageRow row : rows) {
            ApprovalStage stage = repository.findById(row.stageCode())
                    .orElseThrow(() -> new BusinessException("审批环节不存在：" + row.stageCode()));
            if ("AFFAIRS".equals(row.stageCode()) && (row.enabled() == null || row.enabled() != 1)) {
                throw new BusinessException("院系教务终审环节不能停用，否则无人能通过申请");
            }
            stage.setStageName(row.stageName());
            stage.setRoleCodes(row.roleCodes());
            stage.setEnabled(row.enabled() == null ? 1 : row.enabled());
            repository.save(stage);
        }
        return ApiResponse.ok("审批环节已保存", null);
    }

    private Dtos.ApprovalStageRow toRow(ApprovalStage s) {
        return new Dtos.ApprovalStageRow(s.getStageCode(), s.getSeq(), s.getStageName(), s.getRoleCodes(), s.getEnabled());
    }
}
