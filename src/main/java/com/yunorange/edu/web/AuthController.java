package com.yunorange.edu.web;

import com.yunorange.edu.common.ApiResponse;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.service.AuthService;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.security.core.Authentication;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.*;

/**
 * 认证接口（对应接口清单 API-01 / API-02）。
 * <p>Controller 只做「收参数 → 调 Service → 包响应」，业务规则全部沉在 Service 里，
 * 这样分层清晰，答辩问「业务逻辑写在哪」时可以直接指。</p>
 */
@RestController
@RequestMapping("/api/auth")
@Tag(name = "认证", description = "认证相关接口")
public class AuthController {

    private final AuthService authService;
    private final com.yunorange.edu.service.PasswordResetService passwordResetService;

    public AuthController(AuthService authService, com.yunorange.edu.service.PasswordResetService passwordResetService) {
        this.authService = authService;
        this.passwordResetService = passwordResetService;
    }

    /** 登录：不需要令牌 */
    @PostMapping("/login")
    public ApiResponse<Dtos.LoginResponse> login(@RequestBody Dtos.LoginRequest req, HttpServletRequest request) {
        return ApiResponse.ok("登录成功", authService.login(req, request.getRemoteAddr()));
    }

    /** 修改密码：学生与教师首次登录时用它完成「注册」，也支持后续自助修改 */
    @PostMapping("/change-password")
    public ApiResponse<Dtos.LoginResponse> changePassword(@RequestBody Dtos.ChangePasswordRequest req, Authentication auth) {
        // 返回新的令牌与用户信息，前端直接写入登录态并进入系统
        return ApiResponse.ok("密码已更新", authService.changePassword(auth.getName(), req));
    }

    /** 忘记密码第一步：输入账号获取验证码（演示环境在响应里直接返回验证码） */
    @PostMapping("/forgot-password/code")
    public ApiResponse<Dtos.ForgotCodeResponse> forgotCode(@RequestBody Dtos.ForgotRequest req) {
        return ApiResponse.ok("验证码已生成", passwordResetService.requestCode(req == null ? null : req.username()));
    }

    /** 忘记密码第二步：验证码 + 新密码重置密码 */
    @PostMapping("/forgot-password/reset")
    public ApiResponse<Void> forgotReset(@RequestBody Dtos.ResetPasswordRequest req) {
        return ApiResponse.ok(passwordResetService.reset(req), null);
    }

    /** 当前登录用户：前端刷新页面后用它恢复身份与菜单权限 */
    @GetMapping("/me")
    public ApiResponse<Dtos.UserInfo> me(Authentication auth) {
        return ApiResponse.ok(authService.me(auth.getName()));
    }
}
