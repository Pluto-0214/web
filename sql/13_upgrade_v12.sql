-- =====================================================================
-- 云橙教务 · v12 升级脚本（忘记密码改用图形验证码）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 13_upgrade_v12.sql
-- =====================================================================
USE edu_affairs;
SET NAMES utf8mb4;

DROP TABLE IF EXISTS password_reset_code;
DROP TABLE IF EXISTS captcha_code;
CREATE TABLE captcha_code (
  id         VARCHAR(40) NOT NULL COMMENT '图形验证码 id（随机，前端提交时带上）',
  code       VARCHAR(10) NOT NULL COMMENT '4 位图形验证码（不区分大小写）',
  expires_at DATETIME    NOT NULL COMMENT '过期时间（5 分钟）',
  used       TINYINT     NOT NULL DEFAULT 0 COMMENT '0=未使用 1=已使用',
  attempts   INT         NOT NULL DEFAULT 0 COMMENT '校验失败次数（最多 5 次）',
  created_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_captcha_expires (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='图形验证码（忘记密码）';
