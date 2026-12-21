package com.yunorange.edu.config;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.yunorange.edu.common.ApiResponse;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.MediaType;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.CorsConfigurationSource;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;

import java.io.IOException;
import java.util.List;

/**
 * Spring Security 6 配置。
 *
 * <p>三个关键点：</p>
 * <ol>
 *   <li><b>无状态</b>：{@code SessionCreationPolicy.STATELESS}，不用 Session，只认 JWT；</li>
 *   <li><b>关 CSRF</b>：前后端分离且没有 Cookie 会话，CSRF 防护没有意义，开着反而会让 POST 全部 403；</li>
 *   <li><b>方法级鉴权</b>：{@code @EnableMethodSecurity} 让 Controller 上的
 *       {@code @PreAuthorize("hasRole('AFFAIRS')")} 生效，这是 RBAC 的后端兜底，
 *       即使前端把按钮藏起来，接口也照样拦得住（防越权）。</li>
 * </ol>
 */
@Configuration
@EnableMethodSecurity
public class SecurityConfig {

    private final ObjectMapper objectMapper;

    public SecurityConfig(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }

    /** 密码用 BCrypt：同一个明文每次加密结果都不同（自带盐），不可逆 */
    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http, JwtService jwtService,
                                           com.yunorange.edu.repository.SysUserRepository userRepository,
                                           com.yunorange.edu.service.PermissionService permissionService) throws Exception {
        http
            .csrf(AbstractHttpConfigurer::disable)
            .cors(cors -> cors.configurationSource(corsConfigurationSource()))
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(auth -> auth
                    // 登录接口、接口文档与静态页面必须放行，否则打不开
                    .requestMatchers("/api/auth/login").permitAll()
                    .requestMatchers("/api/auth/forgot-password/**").permitAll()
                    .requestMatchers("/doc.html", "/webjars/**", "/v3/api-docs/**",
                            "/swagger-ui/**", "/swagger-resources/**", "/favicon.ico").permitAll()
                    .requestMatchers("/", "/index.html", "/assets/**", "/error").permitAll()
                    // 其余接口一律要求已认证
                    .requestMatchers("/api/**").authenticated()
                    .anyRequest().permitAll())
            .exceptionHandling(ex -> ex
                    .authenticationEntryPoint((req, resp, e) -> writeJson(resp, 401, "登录状态已失效，请重新登录"))
                    .accessDeniedHandler((req, resp, e) -> writeJson(resp, 403, "当前角色无权访问该功能")))
            .addFilterBefore(new JwtAuthFilter(jwtService, userRepository, permissionService), UsernamePasswordAuthenticationFilter.class);
        return http.build();
    }

    /** 开发期允许前端独立端口跨域调试；打包部署时同源，不受影响 */
    @Bean
    public CorsConfigurationSource corsConfigurationSource() {
        CorsConfiguration cfg = new CorsConfiguration();
        cfg.setAllowedOriginPatterns(List.of("*"));
        cfg.setAllowedMethods(List.of("GET", "POST", "PUT", "DELETE", "OPTIONS"));
        cfg.setAllowedHeaders(List.of("*"));
        UrlBasedCorsConfigurationSource source = new UrlBasedCorsConfigurationSource();
        source.registerCorsConfiguration("/api/**", cfg);
        return source;
    }

    /** 统一把 401/403 也写成 JSON，前端不用区分「接口错误」和「HTML 错误页」 */
    private void writeJson(HttpServletResponse response, int code, String message) throws IOException {
        response.setStatus(code);
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        response.setCharacterEncoding("UTF-8");
        response.getWriter().write(objectMapper.writeValueAsString(ApiResponse.fail(code, message)));
    }
}
