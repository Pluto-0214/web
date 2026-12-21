package com.yunorange.edu.repository;

import com.yunorange.edu.domain.CaptchaCode;
import org.springframework.data.jpa.repository.JpaRepository;

import java.time.LocalDateTime;

public interface CaptchaCodeRepository extends JpaRepository<CaptchaCode, String> {

    /** 清理过期超过一天的验证码，避免表无限增长 */
    void deleteByExpiresAtBefore(LocalDateTime time);
}
