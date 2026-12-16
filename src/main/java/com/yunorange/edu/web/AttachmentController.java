package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.AttachmentService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.List;

/** 异动申请附件接口：上传、列表、下载、删除。 */
@RestController
@RequestMapping("/api/attachments")
@Tag(name = "异动附件", description = "申请证明材料的上传与下载")
public class AttachmentController {

    private final AttachmentService attachmentService;

    public AttachmentController(AttachmentService attachmentService) {
        this.attachmentService = attachmentService;
    }

    @PostMapping("/{changeId}")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "上传附件", description = "pdf/jpg/jpeg/png/doc/docx，单个不超过 5MB")
    public ApiResponse<Dtos.AttachmentRow> upload(@PathVariable Long changeId,
                                                 @RequestParam("file") MultipartFile file) {
        return ApiResponse.ok("上传成功", attachmentService.upload(changeId, file));
    }

    @GetMapping("/{changeId}")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "某条申请的附件列表")
    public ApiResponse<List<Dtos.AttachmentRow>> list(@PathVariable Long changeId) {
        return ApiResponse.ok(attachmentService.list(changeId));
    }

    @GetMapping("/download/{attachmentId}")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "下载附件", description = "鉴权后下载，中文文件名按 RFC 5987 编码")
    public ResponseEntity<byte[]> download(@PathVariable Long attachmentId) throws IOException {
        AttachmentService.DownloadFile f = attachmentService.download(attachmentId);
        String encoded = URLEncoder.encode(f.fileName(), StandardCharsets.UTF_8).replace("+", "%20");
        MediaType type = MediaType.APPLICATION_OCTET_STREAM;
        if (f.contentType() != null) {
            try {
                type = MediaType.parseMediaType(f.contentType());
            } catch (Exception ignored) {
            }
        }
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION,
                        "attachment; filename=\"" + encoded + "\"; filename*=UTF-8''" + encoded)
                .contentType(type)
                .contentLength(f.bytes().length)
                .body(f.bytes());
    }

    @DeleteMapping("/{attachmentId}")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "删除附件", description = "只有草稿状态学生可删；管理员/教务不受限")
    public ApiResponse<Void> delete(@PathVariable Long attachmentId) {
        attachmentService.delete(attachmentId);
        return ApiResponse.ok("附件已删除", null);
    }
}
