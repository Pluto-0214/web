-- =====================================================================
-- 云橙教务 · v7 升级脚本（权限码驱动：成绩发布 / 预警处理）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 08_upgrade_v7.sql
-- =====================================================================
USE edu_affairs;
SET NAMES utf8mb4;

INSERT IGNORE INTO sys_permission (perm_code, perm_name, module) VALUES
  ('score:publish', '成绩发布', '成绩'),
  ('warning:manage', '预警生成与处理', '预警');

INSERT IGNORE INTO sys_role_permission (role_code, perm_code) VALUES
  ('ADMIN', 'score:publish'), ('AFFAIRS', 'score:publish'),
  ('ADMIN', 'warning:manage'), ('AFFAIRS', 'warning:manage');
