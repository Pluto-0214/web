package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.CreditService;
import com.yunorange.edu.service.MetaService;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

/** 基础数据与学分查询接口。 */
@RestController
@RequestMapping("/api")
@Tag(name = "基础数据与学分", description = "基础数据与学分相关接口")
public class CommonController {

    private final MetaService metaService;
    private final CreditService creditService;
    private final com.yunorange.edu.service.CurrentUser currentUser;
    private final com.yunorange.edu.repository.StudentRepository studentRepository;

    public CommonController(MetaService metaService, CreditService creditService,
                            com.yunorange.edu.service.CurrentUser currentUser,
                            com.yunorange.edu.repository.StudentRepository studentRepository) {
        this.metaService = metaService;
        this.creditService = creditService;
        this.currentUser = currentUser;
        this.studentRepository = studentRepository;
    }

    /** 院系/专业/班级/学期/异动类型：一次取全，前端渲染所有筛选器 */
    @GetMapping("/meta")
    public ApiResponse<Dtos.MetaData> meta() {
        return ApiResponse.ok(metaService.load());
    }

    /** 学分进度（API-07）：学生详情页与毕业审核共用同一套计算逻辑 */
    @GetMapping("/credits/{studentId}")
    @PreAuthorize("hasAnyAuthority('student:view','student:self')")
    public ApiResponse<Dtos.CreditSummary> credits(@PathVariable Long studentId) {
        // 学生只能看自己的学分；辅导员（student:view + 本班范围）与教务按各自范围访问
        if ("STUDENT".equals(currentUser.role())) {
            Long own = studentRepository.findByUserId(currentUser.id())
                    .map(s -> s.getId()).orElse(-1L);
            if (!own.equals(studentId)) {
                throw new com.yunorange.edu.common.BusinessException(403, "只能查看自己的学分");
            }
        }
        return ApiResponse.ok(creditService.summary(studentId));
    }
}
