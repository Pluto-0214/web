package com.yunorange.edu.web;

import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;

/**
 * 单页应用（Vue Router history 模式）的路由回退。
 *
 * <p>前端用 history 模式后，直接刷新 /students 这类地址时服务端没有对应静态文件，
 * 会返回 404。这里只对**已知的前端路由**做转发，而不是挂一个 {@code /**} 的通配资源处理器——
 * 后者会把 Knife4j 的 /doc.html 一起吞掉（实测踩过这个坑）。</p>
 */
@Controller
public class SpaController {

    @GetMapping({
            "/login", "/change-password", "/dashboard", "/students", "/changes",
            "/mine-changes", "/graduation", "/warnings", "/scores", "/score-board",
            "/teachers", "/users", "/logs", "/roles", "/settings", "/my-graduation", "/notices", "/mine", "/profile", "/about", "/forbidden", "/forgot-password"
    })
    public String forwardToIndex() {
        return "forward:/index.html";
    }
}
