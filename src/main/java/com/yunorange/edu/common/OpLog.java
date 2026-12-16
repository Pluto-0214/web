package com.yunorange.edu.common;

import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

/**
 * 操作日志注解：打在 Controller 方法上，由 {@link OpLogAspect} 统一记录
 * 「谁 + 做了什么 + 关键参数」，写进 operation_log 表。
 */
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
public @interface OpLog {

    /** 动作名，例如「修改学籍」「录入成绩」 */
    String value();
}
