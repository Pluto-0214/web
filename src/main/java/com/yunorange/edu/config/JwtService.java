package com.yunorange.edu.config;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.util.Date;

/**
 * JWT 令牌服务。
 *
 * <p>为什么用 JWT 而不是 Session：本项目前后端分离，服务端不保存会话状态，
 * 每次请求在请求头带 {@code Authorization: Bearer <token>}，服务端验签即可知道「你是谁」。
 * 这也正是需求说明书第 5 节写明的鉴权方式。</p>
 *
 * <p>jjwt 0.12.x 的 API 与老教程（0.9.x）差别很大：
 * 签发用 {@code Jwts.builder().subject(...).signWith(key)}，
 * 解析用 {@code Jwts.parser().verifyWith(key).build().parseSignedClaims(...)}。</p>
 */
@Service
public class JwtService {

    private final SecretKey key;
    private final long ttlMillis;

    public JwtService(@Value("${app.jwt.secret}") String secret,
                      @Value("${app.jwt.ttl-hours:8}") long ttlHours) {
        byte[] bytes = secret.getBytes(StandardCharsets.UTF_8);
        if (bytes.length < 32) {
            // HS256 要求密钥至少 256 位，配置错时启动即失败，比运行时才发现好
            throw new IllegalStateException("app.jwt.secret 至少需要 32 个字符");
        }
        this.key = Keys.hmacShaKeyFor(bytes);
        this.ttlMillis = ttlHours * 3600_000L;
    }

    /** 签发令牌：把用户名、用户 id、角色写进 payload，前端可直接解出角色做菜单控制 */
    public String issue(Long userId, String username, String realName, String roleCode) {
        return issue(userId, username, realName, roleCode, 0);
    }

    /** ver 是账号的令牌版本：用户改密后版本 +1，旧令牌验签通过但版本对不上，会被过滤器拒绝 */
    public String issue(Long userId, String username, String realName, String roleCode, int version) {
        Date now = new Date();
        return Jwts.builder()
                .subject(username)
                .claim("uid", userId)
                .claim("name", realName)
                .claim("role", roleCode)
                .claim("ver", version)
                .issuedAt(now)
                .expiration(new Date(now.getTime() + ttlMillis))
                .signWith(key)
                .compact();
    }

    /**
     * 校验并解析令牌。
     * <p>签名不对、格式不对、已过期都会抛出 JwtException，由调用方转成 401。</p>
     */
    public Claims parse(String token) {
        return Jwts.parser().verifyWith(key).build().parseSignedClaims(token).getPayload();
    }
}
