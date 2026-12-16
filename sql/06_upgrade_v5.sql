-- =====================================================================
-- 云橙教务 · v5 升级脚本（第 4 批：用户增删、RBAC 三表、院系数据隔离、审批流配置）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 06_upgrade_v5.sql
-- =====================================================================

USE edu_affairs;
SET NAMES utf8mb4;

-- 1. 用户归属院系（非空时，该账号只管理本院数据；ADMIN 不受限） ------------
ALTER TABLE sys_user
  ADD COLUMN dept_id BIGINT NULL COMMENT '所属院系（为空表示不限院系）';
ALTER TABLE sys_user ADD INDEX idx_user_dept (dept_id);

-- 演示账号：只管理计算机学院的教务管理员（密码与 admin 相同，即 123456）
INSERT IGNORE INTO sys_user
  (username, password, real_name, role_code, must_change_password, teacher_id, status,
   fail_count, lock_until, created_at, password_changed_at, token_version, dept_id)
SELECT 'affairs_cs', password, '计算机学院教务', 'AFFAIRS', 0, NULL, 1, 0, NULL, NOW(), NOW(), 0, 1
FROM sys_user WHERE username = 'admin' LIMIT 1;

-- 2. 角色 / 权限 / 角色权限 三张表 ------------------------------------------
DROP TABLE IF EXISTS sys_role_permission;
DROP TABLE IF EXISTS sys_permission;
DROP TABLE IF EXISTS sys_role;

CREATE TABLE sys_role (
  role_code   VARCHAR(20)  NOT NULL COMMENT '角色编码',
  role_name   VARCHAR(50)  NOT NULL COMMENT '角色名称',
  description VARCHAR(255)          COMMENT '说明',
  PRIMARY KEY (role_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色表';

CREATE TABLE sys_permission (
  perm_code VARCHAR(40) NOT NULL COMMENT '权限码',
  perm_name VARCHAR(60) NOT NULL COMMENT '权限名称',
  module    VARCHAR(30)          COMMENT '所属模块',
  PRIMARY KEY (perm_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='权限表';

CREATE TABLE sys_role_permission (
  id        BIGINT      NOT NULL AUTO_INCREMENT,
  role_code VARCHAR(20) NOT NULL,
  perm_code VARCHAR(40) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uk_rp (role_code, perm_code),
  CONSTRAINT fk_rp_role FOREIGN KEY (role_code) REFERENCES sys_role (role_code),
  CONSTRAINT fk_rp_perm FOREIGN KEY (perm_code) REFERENCES sys_permission (perm_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色-权限关系表';

INSERT INTO sys_role (role_code, role_name, description) VALUES
  ('ADMIN', '系统管理员', '平台维护者，拥有全部权限'),
  ('AFFAIRS', '教务管理员', '学籍、异动终审、毕业、预警、教师管理、成绩查询'),
  ('TEACHER', '任课老师', '按课程生成，只能录入本人课程成绩'),
  ('COUNSELOR', '辅导员', '按班级生成，审核本班异动、查看本班学生与成绩'),
  ('STUDENT', '学生', '查看本人学籍、提交异动、接收通知');

INSERT INTO sys_permission (perm_code, perm_name, module) VALUES
  ('dashboard:view', '驾驶舱', '统计'),
  ('student:view', '学籍查看', '学籍'),
  ('student:edit', '学籍编辑', '学籍'),
  ('student:self', '我的学籍', '学籍'),
  ('change:view', '异动查看', '异动'),
  ('change:apply', '异动申请', '异动'),
  ('change:teacher_audit', '辅导员审核', '异动'),
  ('change:audit', '教务处终审', '异动'),
  ('change:archive', '异动归档', '异动'),
  ('graduation:audit', '毕业审核', '毕业'),
  ('warning:view', '学业预警', '预警'),
  ('user:manage', '用户管理', '系统'),
  ('teacher:manage', '教师管理', '系统'),
  ('score:entry', '成绩录入', '成绩'),
  ('score:view', '成绩查询', '成绩'),
  ('notice:view', '通知中心', '通知'),
  ('log:view', '操作日志', '系统'),
  ('setting:manage', '系统设置', '系统'),
  ('role:manage', '角色权限', '系统');

INSERT INTO sys_role_permission (role_code, perm_code) VALUES
  ('ADMIN', 'dashboard:view'), ('ADMIN', 'student:view'), ('ADMIN', 'student:edit'),
  ('ADMIN', 'change:view'), ('ADMIN', 'change:audit'), ('ADMIN', 'change:archive'),
  ('ADMIN', 'graduation:audit'), ('ADMIN', 'warning:view'), ('ADMIN', 'user:manage'),
  ('ADMIN', 'teacher:manage'), ('ADMIN', 'score:view'), ('ADMIN', 'notice:view'),
  ('ADMIN', 'log:view'), ('ADMIN', 'setting:manage'), ('ADMIN', 'role:manage'),
  ('AFFAIRS', 'dashboard:view'), ('AFFAIRS', 'student:view'), ('AFFAIRS', 'student:edit'),
  ('AFFAIRS', 'change:view'), ('AFFAIRS', 'change:audit'), ('AFFAIRS', 'change:archive'),
  ('AFFAIRS', 'graduation:audit'), ('AFFAIRS', 'warning:view'), ('AFFAIRS', 'teacher:manage'),
  ('AFFAIRS', 'score:view'), ('AFFAIRS', 'notice:view'), ('AFFAIRS', 'log:view'),
  ('TEACHER', 'score:entry'), ('TEACHER', 'notice:view'),
  ('COUNSELOR', 'dashboard:view'), ('COUNSELOR', 'student:view'), ('COUNSELOR', 'score:view'),
  ('COUNSELOR', 'change:view'), ('COUNSELOR', 'change:teacher_audit'), ('COUNSELOR', 'warning:view'),
  ('COUNSELOR', 'notice:view'),
  ('STUDENT', 'student:self'), ('STUDENT', 'change:apply'), ('STUDENT', 'notice:view');

-- 3. 审批流配置：异动审批环节（可开关、可配参与角色） -----------------------
DROP TABLE IF EXISTS approval_stage;
CREATE TABLE approval_stage (
  stage_code VARCHAR(20)  NOT NULL COMMENT '环节编码：TEACHER / AFFAIRS',
  seq        INT          NOT NULL COMMENT '顺序',
  stage_name VARCHAR(50)  NOT NULL COMMENT '环节名称',
  role_codes VARCHAR(120) NOT NULL COMMENT '可处理该环节的角色，逗号分隔',
  enabled    TINYINT      NOT NULL DEFAULT 1 COMMENT '1=启用，0=跳过该环节',
  PRIMARY KEY (stage_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='异议审批环节配置';

INSERT INTO approval_stage (stage_code, seq, stage_name, role_codes, enabled) VALUES
  ('TEACHER', 1, '辅导员审核', 'COUNSELOR', 1),
  ('AFFAIRS', 2, '教务处终审', 'ADMIN,AFFAIRS', 1);
