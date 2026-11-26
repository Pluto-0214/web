package com.yunorange.edu.common;

import java.util.List;

/**
 * 分页结果包装。
 *
 * @param records 当前页数据
 * @param total   总记录数（前端分页组件用它算总页数）
 * @param current 当前页码，从 1 开始
 * @param size    每页条数
 */
public record PageResult<T>(List<T> records, long total, int current, int size) {

    public static <T> PageResult<T> of(List<T> records, long total, int current, int size) {
        return new PageResult<>(records, total, current, size);
    }
}
