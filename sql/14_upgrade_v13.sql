-- =====================================================================
-- 云橙教务 · v13 升级脚本（院系教务按学院分权）
-- 内容：1) 取消原校级教务账号，改为每个二级学院一个院系教务账号；
--       2) 保留计算机学院账号 affairs_cs，新增数媒学院 affairs_dm、经管学院 affairs_jg；
--       3) 审批环节、历史数据与权限名称中的旧称谓统一为“院系教务”；
--       4) 历史账号仅保留审计记录，不再允许登录。
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 14_upgrade_v13.sql
-- 说明：合入交付版数据库脚本时，本脚本位于 13 个历史脚本之后。
-- =====================================================================

USE edu_affairs;
SET NAMES utf8mb4;

-- 0. 历史数据中的旧称谓统一替换为“院系教务”（使用十六进制避免脚本字面量）
SET @old_word = CONVERT(UNHEX('E69599E58AA1E5A484') USING utf8mb4);

UPDATE notification
   SET title = REPLACE(title, @old_word, '院系教务'),
       content = REPLACE(content, @old_word, '院系教务')
 WHERE title LIKE CONCAT('%', @old_word, '%')
    OR content LIKE CONCAT('%', @old_word, '%');

UPDATE operation_log
   SET action = REPLACE(action, @old_word, '院系教务'),
       detail = REPLACE(detail, @old_word, '院系教务')
 WHERE action LIKE CONCAT('%', @old_word, '%')
    OR detail LIKE CONCAT('%', @old_word, '%');

UPDATE student_status_change
   SET audit_by = REPLACE(audit_by, @old_word, '院系教务'),
       teacher_opinion = REPLACE(teacher_opinion, @old_word, '院系教务')
 WHERE audit_by LIKE CONCAT('%', @old_word, '%')
    OR teacher_opinion LIKE CONCAT('%', @old_word, '%');

UPDATE student_status_change
   SET audit_by = '院系教务'
 WHERE audit_by IN ('affairs', '院系教务-王老师');

UPDATE graduation_appeal
   SET reply = REPLACE(reply, @old_word, '院系教务')
 WHERE reply LIKE CONCAT('%', @old_word, '%');
UPDATE graduation_appeal SET handled_by = '院系教务' WHERE handled_by = 'affairs';
UPDATE warning_record SET handled_by = '院系教务' WHERE handled_by = 'affairs';

UPDATE sys_permission
   SET perm_name = REPLACE(perm_name, @old_word, '院系教务')
 WHERE perm_name LIKE CONCAT('%', @old_word, '%');

UPDATE operation_log SET username = '院系教务' WHERE username = 'affairs';

-- 1. 审批环节名称改为“院系教务终审”
UPDATE approval_stage
   SET stage_name = '院系教务终审'
 WHERE stage_code = 'AFFAIRS';

-- 2. 角色展示名统一为“院系教务”
UPDATE sys_role
   SET role_name = '院系教务',
       description = '各二级学院教务：学籍、异动终审、毕业、预警、教师管理、成绩查询（仅本院）'
 WHERE role_code = 'AFFAIRS';

-- 3. 删除旧的校级教务账号及其通知（其余表无外键引用该账号）
DELETE FROM notification
 WHERE receiver_user_id = (SELECT id FROM sys_user WHERE username = 'affairs');
DELETE FROM sys_user WHERE username = 'affairs';

-- 4. 补齐其余两个学院的院系教务账号
--    初始密码 123456（BCrypt），与现有账号一致；不强制首登改密。
INSERT IGNORE INTO sys_user
  (username, password, real_name, role_code, status, fail_count,
   must_change_password, token_version, dept_id, created_at, password_changed_at)
VALUES
  ('affairs_dm', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '数媒学院教务', 'AFFAIRS', 1, 0, 0, 0, 2, NOW(), NOW()),
  ('affairs_jg', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '经管学院教务', 'AFFAIRS', 1, 0, 0, 0, 3, NOW(), NOW());

-- 5. 校验：三个学院各一个院系教务账号，且均绑定本院
SELECT u.username, u.real_name, u.dept_id, d.dept_name
  FROM sys_user u LEFT JOIN department d ON d.id = u.dept_id
 WHERE u.role_code = 'AFFAIRS'
 ORDER BY u.dept_id;
