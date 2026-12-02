package com.yunorange.edu.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.core.io.ClassPathResource;
import org.springframework.core.io.Resource;
import org.springframework.web.servlet.config.annotation.ResourceHandlerRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;
import org.springframework.web.servlet.resource.PathResourceResolver;

import java.io.IOException;

/**
 * 单页应用（Vue Router history 模式）的前端路由回退。
 *
 * <p>问题：前端用 history 模式后，直接刷新 /students 这类地址时，
 * 服务端找不到对应静态文件，会返回 404。</p>
 *
 * <p>解决：所有静态资源请求先按真实文件查找；找不到且不像接口/文档/静态资源时，
 * 统一返回 index.html，交给前端路由接管。</p>
 */
@Configuration
public class SpaWebConfig implements WebMvcConfigurer {

    @Override
    public void addResourceHandlers(ResourceHandlerRegistry registry) {
        registry.addResourceHandler("/**")
                .addResourceLocations("classpath:/static/")
                .resourceChain(true)
                .addResolver(new PathResourceResolver() {
                    @Override
                    protected Resource getResource(String resourcePath, Resource location) throws IOException {
                        Resource requested = location.createRelative(resourcePath);
                        if (requested.exists() && requested.isReadable()) {
                            return requested;
                        }
                        // 接口、接口文档、静态资源不参与回退，避免把 404 变成首页
                        if (isApiLike(resourcePath)) {
                            return null;
                        }
                        return new ClassPathResource("/static/index.html");
                    }

                    private boolean isApiLike(String path) {
                        return path.startsWith("api/")
                                || path.startsWith("v3/")
                                || path.startsWith("webjars/")
                                || path.startsWith("swagger-ui")
                                || path.startsWith("doc.html")
                                || path.startsWith("assets/")
                                || path.startsWith("error");
                    }
                });
    }
}
