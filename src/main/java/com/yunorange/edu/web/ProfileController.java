package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.ProfileService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** 「我的信息」：当前登录人的身份、管理班级 / 任教课程。 */
@RestController
@RequestMapping("/api/profile")
@Tag(name = "我的信息", description = "当前登录人的身份信息与管理范围")
public class ProfileController {

    private final ProfileService profileService;

    public ProfileController(ProfileService profileService) {
        this.profileService = profileService;
    }

    @GetMapping("/me")
    @PreAuthorize("hasAuthority('profile:view')")
    @Operation(summary = "我的信息", description = "辅导员返回管理班级，任课老师返回任教课程，学生返回本人学籍")
    public ApiResponse<Dtos.ProfileInfo> me() {
        return ApiResponse.ok(profileService.me());
    }
}
