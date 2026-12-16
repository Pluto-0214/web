package com.yunorange.edu.web;

import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.ExcelExportService;
import com.yunorange.edu.service.GraduationService;
import com.yunorange.edu.service.StudentService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.List;

/**
 * 报表导出接口（API-22）。对应功能 RPT-02，按当前筛选条件导出 Excel。
 *
 * <p>响应头用 RFC 5987 的 {@code filename*=UTF-8''} 形式传递中文文件名，
 * 避免浏览器下载时文件名乱码。</p>
 */
@RestController
@RequestMapping("/api/export")
@Tag(name = "报表导出", description = "按筛选条件导出 Excel")
public class ExportController {

    private static final MediaType XLSX =
            MediaType.parseMediaType("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");

    private final ExcelExportService excelService;
    private final StudentService studentService;
    private final GraduationService graduationService;

    public ExportController(ExcelExportService excelService, StudentService studentService,
                            GraduationService graduationService) {
        this.excelService = excelService;
        this.studentService = studentService;
        this.graduationService = graduationService;
    }

    @GetMapping("/students")
    @PreAuthorize("hasAuthority('student:view')")
    @Operation(summary = "导出学籍名册", description = "支持与学籍列表相同的筛选条件")
    public ResponseEntity<byte[]> exportStudents(
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) Long classId,
            @RequestParam(required = false) Long majorId,
            @RequestParam(required = false) String status) throws IOException {
        List<Dtos.StudentRow> rows = studentService.listAll(keyword, classId, majorId, status);
        byte[] bytes = excelService.students(rows);
        return file(bytes, "学籍名册", rows.size());
    }

    @GetMapping("/graduation")
    @PreAuthorize("hasAuthority('graduation:audit')")
    @Operation(summary = "导出毕业审核结果", description = "按状态（待审核/通过/未通过）与关键字筛选")
    public ResponseEntity<byte[]> exportGraduation(
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String keyword) throws IOException {
        List<Dtos.GraduationRow> rows = graduationService.listAll(status, keyword);
        byte[] bytes = excelService.graduation(rows);
        return file(bytes, "毕业审核结果", rows.size());
    }

    /** 统一设置下载响应头 */
    private ResponseEntity<byte[]> file(byte[] bytes, String name, int count) {
        String filename = name + "_" + excelService.timestamp() + "_" + count + "条.xlsx";
        String encoded = URLEncoder.encode(filename, StandardCharsets.UTF_8).replace("+", "%20");
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION,
                        "attachment; filename=\"" + encoded + "\"; filename*=UTF-8''" + encoded)
                .contentType(XLSX)
                .contentLength(bytes.length)
                .body(bytes);
    }
}
