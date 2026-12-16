package com.yunorange.edu.config;

import io.jsonwebtoken.Claims;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.List;

/**
 * JWT 认证过滤器：每个请求进来先看请求头里有没有令牌。
 *
 * <p>处理流程：</p>
 * <ol>
 *   <li>取 {@code Authorization} 头，必须以 "Bearer " 开头；</li>
 *   <li>验签解析，成功则把「用户名 + ROLE_角色」放进 SecurityContext；</li>
 *   <li>任何一步失败都不直接返回错误，而是放行——后续的授权规则自然会拦下未认证请求，
 *       这样公开接口（如登录）不会被误伤。</li>
 * </ol>
 *
 * <p>注意：这个类没有加 @Component，而是由 SecurityConfig 手工 new 出来。
 * 因为 Spring Boot 会把容器里的 Filter 自动注册到 Servlet 链上，
 * 如果这里再加 @Component，过滤器会执行两次。</p>
 */
public class JwtAuthFilter extends OncePerRequestFilter {

    private final JwtService jwtService;
    private final com.yunorange.edu.repository.SysUserRepository userRepository;
    private final com.yunorange.edu.service.PermissionService permissionService;

    public JwtAuthFilter(JwtService jwtService, com.yunorange.edu.repository.SysUserRepository userRepository,
                         com.yunorange.edu.service.PermissionService permissionService) {
        this.jwtService = jwtService;
        this.userRepository = userRepository;
        this.permissionService = permissionService;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                    FilterChain chain) throws ServletException, IOException {
        String header = request.getHeader("Authorization");
        if (header != null && header.startsWith("Bearer ")) {
            String token = header.substring(7).trim();
            try {
                Claims claims = jwtService.parse(token);
                String username = claims.getSubject();
                String role = claims.get("role", String.class);

                // 校验账号仍存在、未被禁用、且令牌版本与账号一致（改密后旧令牌作废）
                Integer claimVer = claims.get("ver", Integer.class);
                var user = userRepository.findByUsername(username).orElse(null);
                if (user == null || user.getStatus() == null || user.getStatus() != 1) {
                    SecurityContextHolder.clearContext();
                    chain.doFilter(request, response);
                    return;
                }
                int serverVer = user.getTokenVersion() == null ? 0 : user.getTokenVersion();
                int tokenVer = claimVer == null ? 0 : claimVer;
                if (serverVer != tokenVer) {
                    SecurityContextHolder.clearContext();
                    chain.doFilter(request, response);
                    return;
                }

                // 同时放入 ROLE_xxx 与权限码：接口按权限码拦截，管理员在「角色权限」里的配置立即生效
                List<SimpleGrantedAuthority> authorities = new java.util.ArrayList<>();
                authorities.add(new SimpleGrantedAuthority("ROLE_" + role));
                for (String perm : permissionService.permissionsOf(role)) {
                    authorities.add(new SimpleGrantedAuthority(perm));
                }
                var auth = new UsernamePasswordAuthenticationToken(username, null, authorities);
                SecurityContextHolder.getContext().setAuthentication(auth);
            } catch (Exception ignored) {
                // 令牌无效：清空上下文，交给 AuthorizationFilter 返回 401
                SecurityContextHolder.clearContext();
            }
        }
        chain.doFilter(request, response);
    }
}
