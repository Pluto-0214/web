package com.yunorange.edu.common;

/**
 * 业务异常。
 * <p>Service 层遇到「可以预期」的错误（如重复提交、状态不允许）时抛出它，
 * 由 {@link GlobalExceptionHandler} 统一转成 JSON，避免每个接口都写 try-catch。</p>
 */
public class BusinessException extends RuntimeException {

    private final int code;

    public BusinessException(String message) {
        this(400, message);
    }

    public BusinessException(int code, String message) {
        super(message);
        this.code = code;
    }

    public int getCode() {
        return code;
    }
}
