package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.StudentService;
import org.springframework.security.access.prepost.PreAuthorize;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.*;

/**
 * 学籍管理接口（API-03 ～ API-05）。
 *
 * <p>权限设计：查询类接口给管理员、教务、教师都开放（教师需要看本班学生）；
 * 增删改只给管理员和教务。即使前端把按钮隐藏了，后端的 @PreAuthorize 仍然会拦截，
 * 这就是需求文档里「防止越权访问」的落地方式。</p>
 */
@RestController
@RequestMapping("/api/students")
@Tag(name = "学籍管理", description = "学籍管理相关接口")
public class StudentController {

    private final StudentService studentService;

    public StudentController(StudentService studentService) {
        this.studentService = studentService;
    }

    @GetMapping("/page")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS','COUNSELOR')")
    public ApiResponse<PageResult<Dtos.StudentRow>> page(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) Long classId,
            @RequestParam(required = false) Long majorId,
            @RequestParam(required = false) String status) {
        return ApiResponse.ok(studentService.page(page, size, keyword, classId, majorId, status));
    }

    @GetMapping("/{id}")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS','COUNSELOR')")
    public ApiResponse<Dtos.StudentDetail> detail(@PathVariable Long id) {
        return ApiResponse.ok(studentService.detail(id));
    }

    /** 学生查看自己的档案：不需要权限码，只认令牌身份 */
    @PostMapping("/{id}/photo")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "上传学生照片", description = "jpg/png，≤2MB")
    public ApiResponse<Void> uploadPhoto(@PathVariable Long id,
                                        @RequestParam("file") org.springframework.web.multipart.MultipartFile file) {
        studentService.uploadPhoto(id, file);
        return ApiResponse.ok("照片已上传", null);
    }

    @GetMapping("/{id}/photo")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS','COUNSELOR','STUDENT')")
    @Operation(summary = "查看学生照片")
    public org.springframework.http.ResponseEntity<byte[]> photo(@PathVariable Long id) {
        Dtos.PhotoFile f = studentService.photo(id);
        return org.springframework.http.ResponseEntity.ok()
                .contentType(org.springframework.http.MediaType.parseMediaType(f.contentType()))
                .body(f.bytes());
    }

    @PostMapping("/{id}/archive")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "毕业/退学归档", description = "毕业需先通过预审；退学要求学籍状态为退学；归档后学籍只读")
    public ApiResponse<Dtos.StudentArchiveRow> archive(@PathVariable Long id,
                                                       @RequestBody Dtos.StudentArchiveRequest req) {
        return ApiResponse.ok("已归档", studentService.archive(id, req));
    }

    @GetMapping("/{id}/archives")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    @Operation(summary = "归档记录")
    public ApiResponse<java.util.List<Dtos.StudentArchiveRow>> archives(@PathVariable Long id) {
        return ApiResponse.ok(studentService.archives(id));
    }

    @GetMapping("/me")
    public ApiResponse<Dtos.StudentDetail> me(org.springframework.security.core.Authentication auth) {
        return ApiResponse.ok(studentService.detailByUsername(auth.getName()));
    }

    @PostMapping
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Dtos.StudentRow> create(@RequestBody Dtos.StudentSaveRequest req) {
        return ApiResponse.ok("新增成功", studentService.create(req));
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Dtos.StudentRow> update(@PathVariable Long id, @RequestBody Dtos.StudentSaveRequest req) {
        return ApiResponse.ok("保存成功", studentService.update(id, req));
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasAnyRole('ADMIN','AFFAIRS')")
    public ApiResponse<Void> delete(@PathVariable Long id) {
        studentService.delete(id);
        return ApiResponse.ok("删除成功", null);
    }
}
