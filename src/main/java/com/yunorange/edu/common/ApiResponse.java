package com.yunorange.edu.common;

/**
 * 统一响应体。
 * <p>所有接口都返回 {code, message, data} 三段式，前端只需判断 code 即可，
 * 这也是需求说明书第 5 节要求的「统一响应体格式」。</p>
 *
 * <p>code 约定：200 成功；400 参数/业务校验失败；401 未登录或令牌失效；
 * 403 越权；409 业务冲突（重复提交、版本号已变更）。</p>
 *
 * @param <T> 业务数据类型
 */
public record ApiResponse<T>(int code, String message, T data) {

    public static <T> ApiResponse<T> ok(T data) {
        return new ApiResponse<>(200, "ok", data);
    }

    public static <T> ApiResponse<T> ok(String message, T data) {
        return new ApiResponse<>(200, message, data);
    }

    public static <T> ApiResponse<T> fail(int code, String message) {
        return new ApiResponse<>(code, message, null);
    }
}
