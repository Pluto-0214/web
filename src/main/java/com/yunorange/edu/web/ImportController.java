package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.ImportService;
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

/** 批量导入接口（学生 / 教师 / 成绩）。 */
@RestController
@RequestMapping("/api/import")
@Tag(name = "批量导入", description = "学生、教师、成绩的 Excel 批量导入与模板下载")
public class ImportController {

    private static final MediaType XLSX =
            MediaType.parseMediaType("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");

    private final ImportService importService;

    public ImportController(ImportService importService) {
        this.importService = importService;
    }

    @PostMapping("/students")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "批量导入学生", description = "按模板填写：学号可留空自动生成，逐行校验并开户")
    public ApiResponse<Dtos.ImportResult> students(@RequestParam("file") MultipartFile file) throws IOException {
        return ApiResponse.ok("导入完成", importService.importStudents(file));
    }

    @PostMapping("/teachers")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "批量导入教师", description = "工号自动顺延，同时创建登录账号")
    public ApiResponse<Dtos.ImportResult> teachers(@RequestParam("file") MultipartFile file) throws IOException {
        return ApiResponse.ok("导入完成", importService.importTeachers(file));
    }

    @PostMapping("/scores")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "批量导入成绩", description = "已有记录走改分并留痕，没有的走新增")
    public ApiResponse<Dtos.ImportResult> scores(@RequestParam("file") MultipartFile file) throws IOException {
        return ApiResponse.ok("导入完成", importService.importScores(file));
    }

    @PostMapping("/users")
    @PreAuthorize("hasRole('ADMIN')")
    @Operation(summary = "批量导入用户账号", description = "初始密码 123456，首登需改密")
    public ApiResponse<Dtos.ImportResult> users(@RequestParam("file") MultipartFile file) throws IOException {
        return ApiResponse.ok("导入完成", importService.importUsers(file));
    }

    @GetMapping("/template/{type}")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "下载导入模板", description = "type：students / teachers / scores")
    public ResponseEntity<byte[]> template(@PathVariable String type) throws IOException {
        byte[] bytes = importService.template(type);
        String name = switch (type) {
            case "students" -> "学生导入模板.xlsx";
            case "teachers" -> "教师导入模板.xlsx";
            case "scores" -> "成绩导入模板.xlsx";
            case "users" -> "用户导入模板.xlsx";
            default -> "导入模板.xlsx";
        };
        String encoded = URLEncoder.encode(name, StandardCharsets.UTF_8).replace("+", "%20");
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION,
                        "attachment; filename=\"" + encoded + "\"; filename*=UTF-8''" + encoded)
                .contentType(XLSX)
                .body(bytes);
    }
}
