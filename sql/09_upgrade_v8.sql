-- =====================================================================
-- 云橙教务 · v8 升级脚本（毕业审核：手动审核字段）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 09_upgrade_v8.sql
-- =====================================================================
USE edu_affairs;
SET NAMES utf8mb4;

ALTER TABLE graduation_audit
  ADD COLUMN audit_mode VARCHAR(10) NOT NULL DEFAULT 'AUTO' COMMENT 'AUTO=批量自动预审 MANUAL=人工审核',
  ADD COLUMN auditor    VARCHAR(50)  NULL COMMENT '人工审核人（真实姓名）',
  ADD COLUMN audit_note VARCHAR(255) NULL COMMENT '人工审核说明';
