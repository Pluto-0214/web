package com.yunorange.edu.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Contact;
import io.swagger.v3.oas.models.info.Info;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * 接口文档配置（Knife4j / OpenAPI 3）。
 *
 * <p>启动后访问 <b>http://localhost:8317/doc.html</b> 即可看到全部接口，
 * 支持分组浏览、在线填参调试、下载 OpenAPI JSON。
 * 这对应需求说明书第 5 节与验收标准里的「接口文档可在线调试」。</p>
 *
 * <p>文档内容由 springdoc 扫描 Controller 自动生成，配合
 * {@code @Tag}（分组）与 {@code @Operation}（接口说明）补充可读性。</p>
 */
@Configuration
public class OpenApiConfig {

    @Bean
    public OpenAPI eduAffairsOpenAPI() {
        return new OpenAPI()
                .info(new Info()
                        .title("云橙教务 · 学生教务管理系统 API")
                        .description("学籍全生命周期管理：登录鉴权、学籍档案、异动审批、学分与毕业、学业预警、驾驶舱。"
                                + "所有接口统一返回 {code, message, data}；除登录外均需在请求头携带 "
                                + "Authorization: Bearer <token>。")
                        .version("v0.2.0")
                        .contact(new Contact().name("谭程").email("tancheng@stu.scmc.edu.cn")));
    }
}
