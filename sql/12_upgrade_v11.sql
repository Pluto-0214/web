-- =====================================================================
-- 云橙教务 · v11 升级脚本（忘记密码验证码表）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 12_upgrade_v11.sql
-- =====================================================================
USE edu_affairs;
SET NAMES utf8mb4;

DROP TABLE IF EXISTS password_reset_code;
CREATE TABLE password_reset_code (
  id         BIGINT      NOT NULL AUTO_INCREMENT,
  username   VARCHAR(50) NOT NULL COMMENT '申请找回的账号',
  code       VARCHAR(10) NOT NULL COMMENT '6 位数字验证码（演示环境）',
  expires_at DATETIME    NOT NULL COMMENT '过期时间（5 分钟）',
  used       TINYINT     NOT NULL DEFAULT 0 COMMENT '0=未使用 1=已使用/已作废',
  attempts   INT         NOT NULL DEFAULT 0 COMMENT '校验失败次数（最多 5 次）',
  created_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_prc_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='忘记密码验证码';
