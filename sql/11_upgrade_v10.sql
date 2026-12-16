-- =====================================================================
-- 云橙教务 · v10 升级脚本（按常理补齐学生 / 辅导员 / 任课老师的所属院系）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 11_upgrade_v10.sql
-- =====================================================================
USE edu_affairs;
SET NAMES utf8mb4;

-- 1) 学生登录账号：院系 = 所在班级所属专业院系
UPDATE sys_user u
JOIN student s ON s.user_id = u.id
JOIN class_info ci ON ci.id = s.class_id
JOIN major m ON m.id = ci.major_id
SET u.dept_id = m.dept_id
WHERE u.role_code = 'STUDENT';

-- 2) 辅导员：院系 = 所管理班级所属专业院系（同步教师档案）
UPDATE teacher t
JOIN (
  SELECT ca.teacher_id AS teacher_id, MIN(m.dept_id) AS dept_id
  FROM class_advisor ca
  JOIN class_info ci ON ci.id = ca.class_id
  JOIN major m ON m.id = ci.major_id
  GROUP BY ca.teacher_id
) x ON x.teacher_id = t.id
SET t.dept_id = x.dept_id
WHERE t.type = 'COUNSELOR';

-- 3) 辅导员登录账号与教师档案一致
UPDATE sys_user u
JOIN teacher t ON t.id = u.teacher_id
SET u.dept_id = t.dept_id
WHERE u.role_code = 'COUNSELOR';

-- 4) 任课老师登录账号：院系 = 教师档案院系
UPDATE sys_user u
JOIN teacher t ON t.id = u.teacher_id
SET u.dept_id = t.dept_id
WHERE u.role_code = 'TEACHER';
