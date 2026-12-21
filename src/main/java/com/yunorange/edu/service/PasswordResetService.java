package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.domain.CaptchaCode;
import com.yunorange.edu.domain.OperationLog;
import com.yunorange.edu.domain.SysUser;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.CaptchaCodeRepository;
import com.yunorange.edu.repository.OperationLogRepository;
import com.yunorange.edu.repository.SysUserRepository;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import javax.imageio.ImageIO;
import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Font;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.geom.AffineTransform;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.security.SecureRandom;
import java.time.LocalDateTime;
import java.util.Base64;
import java.util.UUID;

/**
 * 忘记密码（图形验证码自助重置）：
 * <ol>
 *   <li>打开页面时生成一张图形验证码（4 位字母数字、不区分大小写、5 分钟有效、最多校验 5 次、点击图片可刷新）；</li>
 *   <li>输入账号、新密码、确认新密码与图形验证码；新密码规则与改密一致（至少 8 位且同时含字母和数字），
 *       不能是初始密码 123456 或与原密码相同；</li>
 *   <li>重置成功后旧令牌全部失效（令牌版本 +1），需要重新登录。</li>
 * </ol>
 */
@Service
public class PasswordResetService {

    private static final char[] CHARS = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ".toCharArray();
    private static final int CODE_LENGTH = 4;
    private static final int EXPIRE_MINUTES = 5;
    private static final int MAX_ATTEMPTS = 5;
    private static final String INITIAL_PASSWORD = "123456";

    private final SysUserRepository userRepository;
    private final CaptchaCodeRepository captchaRepository;
    private final PasswordEncoder passwordEncoder;
    private final OperationLogRepository logRepository;
    private final SecureRandom random = new SecureRandom();

    public PasswordResetService(SysUserRepository userRepository,
                                CaptchaCodeRepository captchaRepository,
                                PasswordEncoder passwordEncoder,
                                OperationLogRepository logRepository) {
        this.userRepository = userRepository;
        this.captchaRepository = captchaRepository;
        this.passwordEncoder = passwordEncoder;
        this.logRepository = logRepository;
    }

    /** 生成一张图形验证码：返回图片（base64 PNG）与验证码 id */
    @Transactional
    public Dtos.CaptchaResponse newCaptcha() {
        LocalDateTime now = LocalDateTime.now();
        captchaRepository.deleteByExpiresAtBefore(now.minusDays(1));

        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < CODE_LENGTH; i++) {
            sb.append(CHARS[random.nextInt(CHARS.length)]);
        }
        String code = sb.toString();
        String id = UUID.randomUUID().toString().replace("-", "");

        CaptchaCode rec = new CaptchaCode();
        rec.setId(id);
        rec.setCode(code);
        rec.setExpiresAt(now.plusMinutes(EXPIRE_MINUTES));
        rec.setUsed(0);
        rec.setAttempts(0);
        rec.setCreatedAt(now);
        captchaRepository.save(rec);

        byte[] png = render(code);
        String base64 = "data:image/png;base64," + Base64.getEncoder().encodeToString(png);
        return new Dtos.CaptchaResponse(id, base64, EXPIRE_MINUTES * 60);
    }

    /** 验证码 + 新密码重置密码 */
    @Transactional
    public String reset(Dtos.ResetPasswordRequest req) {
        if (req == null || !StringUtils.hasText(req.username())
                || !StringUtils.hasText(req.captchaId())
                || !StringUtils.hasText(req.captchaCode())
                || !StringUtils.hasText(req.newPassword())) {
            throw new BusinessException("请填写账号、新密码与图形验证码");
        }
        String uname = req.username().trim();

        String newPwd = req.newPassword().trim();
        if (newPwd.length() < 8) {
            throw new BusinessException("新密码至少 8 位");
        }
        if (!newPwd.matches(".*[A-Za-z].*") || !newPwd.matches(".*\\d.*")) {
            throw new BusinessException("新密码必须同时包含字母和数字");
        }
        if (INITIAL_PASSWORD.equals(newPwd)) {
            throw new BusinessException("新密码不能使用初始密码 123456");
        }

        LocalDateTime now = LocalDateTime.now();
        CaptchaCode rec = captchaRepository.findById(req.captchaId().trim())
                .orElseThrow(() -> new BusinessException("图形验证码已失效，请点击图片刷新"));
        if (rec.getUsed() != null && rec.getUsed() == 1) {
            throw new BusinessException("图形验证码已失效，请点击图片刷新");
        }
        if (rec.getExpiresAt() == null || rec.getExpiresAt().isBefore(now)) {
            throw new BusinessException("图形验证码已过期，请点击图片刷新");
        }
        int attempts = rec.getAttempts() == null ? 0 : rec.getAttempts();
        if (attempts >= MAX_ATTEMPTS) {
            throw new BusinessException("图形验证码错误次数过多，请点击图片刷新验证码");
        }
        if (!rec.getCode().equalsIgnoreCase(req.captchaCode().trim())) {
            rec.setAttempts(attempts + 1);
            captchaRepository.save(rec);
            int left = MAX_ATTEMPTS - (attempts + 1);
            if (left <= 0) {
                throw new BusinessException("图形验证码错误次数过多，请点击图片刷新验证码");
            }
            throw new BusinessException("图形验证码不正确，还可尝试 " + left + " 次");
        }
        // 验证码校验通过后立即作废（一次一用）
        rec.setUsed(1);
        captchaRepository.save(rec);

        SysUser user = userRepository.findByUsername(uname)
                .orElseThrow(() -> new BusinessException("账号不存在，请检查账号是否输入正确"));
        if (user.getStatus() != null && user.getStatus() == 0) {
            throw new BusinessException(403, "该账号已被禁用，请联系管理员");
        }
        if (passwordEncoder.matches(newPwd, user.getPassword())) {
            throw new BusinessException("新密码不能与原密码相同");
        }

        // 重置密码：清除首登改密标记、失败/锁定状态；令牌版本 +1 让旧设备令牌立即失效
        user.setPassword(passwordEncoder.encode(newPwd));
        user.setMustChangePassword(0);
        user.setPasswordChangedAt(now);
        user.setTokenVersion((user.getTokenVersion() == null ? 0 : user.getTokenVersion()) + 1);
        user.setFailCount(0);
        user.setLockUntil(null);
        userRepository.save(user);

        OperationLog log = new OperationLog();
        log.setUsername(uname);
        log.setAction("找回密码");
        log.setDetail("通过图形验证码重置密码");
        logRepository.save(log);

        return "密码已重置，请使用新密码登录";
    }

    /* ==================== 图形验证码绘制 ==================== */

    private byte[] render(String code) {
        int w = 128, h = 44;
        BufferedImage img = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = img.createGraphics();
        try {
            g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
            g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
            g.setColor(new Color(244, 249, 255));
            g.fillRect(0, 0, w, h);

            // 干扰线
            for (int i = 0; i < 5; i++) {
                g.setColor(new Color(150 + random.nextInt(70), 170 + random.nextInt(60), 215 + random.nextInt(35)));
                g.setStroke(new BasicStroke(1.2f + random.nextFloat()));
                g.drawLine(random.nextInt(w), random.nextInt(h), random.nextInt(w), random.nextInt(h));
            }
            // 噪点
            for (int i = 0; i < 45; i++) {
                g.setColor(new Color(150 + random.nextInt(70), 165 + random.nextInt(70), 200 + random.nextInt(50)));
                g.fillOval(random.nextInt(w), random.nextInt(h), 2, 2);
            }
            // 字符：轻微旋转 + 随机深浅蓝色
            g.setFont(new Font(Font.SANS_SERIF, Font.BOLD, 27));
            for (int i = 0; i < code.length(); i++) {
                AffineTransform old = g.getTransform();
                int x = 16 + i * 26 + random.nextInt(4);
                int y = 31 + random.nextInt(6);
                g.rotate(Math.toRadians(random.nextInt(25) - 12), x, y);
                g.setColor(new Color(20 + random.nextInt(60), 60 + random.nextInt(80), 145 + random.nextInt(70)));
                g.drawString(String.valueOf(code.charAt(i)), x, y);
                g.setTransform(old);
            }
        } finally {
            g.dispose();
        }
        try (ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            ImageIO.write(img, "png", out);
            return out.toByteArray();
        } catch (IOException e) {
            throw new BusinessException("图形验证码生成失败，请重试");
        }
    }
}
