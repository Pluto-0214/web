-- =====================================================================
-- 云橙教务 · v9 升级脚本（我的信息权限：辅导员/任课老师/学生可见，管理员/院系教务不显示）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 10_upgrade_v9.sql
-- =====================================================================
USE edu_affairs;
SET NAMES utf8mb4;

INSERT IGNORE INTO sys_permission (perm_code, perm_name, module) VALUES
  ('profile:view', '我的信息', '系统');

INSERT IGNORE INTO sys_role_permission (role_code, perm_code) VALUES
  ('COUNSELOR', 'profile:view'), ('TEACHER', 'profile:view'), ('STUDENT', 'profile:view');
