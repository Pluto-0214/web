-- =====================================================================
-- 云橙教务 · v2 升级脚本（在 v1 的 01_schema.sql + 02_seed.sql 之后执行）
-- 内容：教师体系、课程任课教师、班级辅导员、通知中心、首登改密、三级审批字段
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 03_upgrade_v2.sql
-- =====================================================================

USE edu_affairs;
SET NAMES utf8mb4;

-- 1. 用户表：首登改密标记 + 关联教师 -------------------------------------
ALTER TABLE sys_user
  ADD COLUMN must_change_password TINYINT NOT NULL DEFAULT 0 COMMENT '1=首次登录需修改密码' AFTER role_code,
  ADD COLUMN teacher_id BIGINT NULL COMMENT '教师账号关联的教师记录' AFTER must_change_password;

-- 2. 教师表 ---------------------------------------------------------------
DROP TABLE IF EXISTS teacher;
CREATE TABLE teacher (
  id          BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
  teacher_no  VARCHAR(20) NOT NULL                COMMENT '工号（登录账号）',
  name        VARCHAR(50) NOT NULL                COMMENT '姓名',
  gender      VARCHAR(4)                          COMMENT '性别',
  type        VARCHAR(20) NOT NULL                COMMENT '类型：COURSE=任课老师 / COUNSELOR=辅导员',
  title       VARCHAR(30)                         COMMENT '职称',
  dept_id     BIGINT                              COMMENT '所属院系',
  phone       VARCHAR(20)                         COMMENT '联系电话',
  status      TINYINT     NOT NULL DEFAULT 1      COMMENT '1=在职 / 0=停用',
  created_at  DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_teacher_no (teacher_no),
  KEY idx_teacher_type (type),
  CONSTRAINT fk_teacher_dept FOREIGN KEY (dept_id) REFERENCES department (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='教师表（任课老师与辅导员）';

-- 3. 课程-任课教师（一门课一名任课老师）----------------------------------
DROP TABLE IF EXISTS course_teacher;
CREATE TABLE course_teacher (
  id         BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键',
  course_id  BIGINT NOT NULL                COMMENT '课程',
  teacher_id BIGINT NOT NULL                COMMENT '任课教师',
  PRIMARY KEY (id),
  UNIQUE KEY uk_ct_course (course_id),
  KEY idx_ct_teacher (teacher_id),
  CONSTRAINT fk_ct_course FOREIGN KEY (course_id) REFERENCES course (id),
  CONSTRAINT fk_ct_teacher FOREIGN KEY (teacher_id) REFERENCES teacher (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程任课教师';

-- 4. 班级-辅导员（一个班一名辅导员）--------------------------------------
DROP TABLE IF EXISTS class_advisor;
CREATE TABLE class_advisor (
  id         BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键',
  class_id   BIGINT NOT NULL                COMMENT '班级',
  teacher_id BIGINT NOT NULL                COMMENT '辅导员',
  PRIMARY KEY (id),
  UNIQUE KEY uk_ca_class (class_id),
  KEY idx_ca_teacher (teacher_id),
  CONSTRAINT fk_ca_class FOREIGN KEY (class_id) REFERENCES class_info (id),
  CONSTRAINT fk_ca_teacher FOREIGN KEY (teacher_id) REFERENCES teacher (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='班级辅导员';

-- 5. 通知表 ---------------------------------------------------------------
DROP TABLE IF EXISTS notification;
CREATE TABLE notification (
  id               BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  receiver_user_id BIGINT       NOT NULL                COMMENT '接收人（用户 id）',
  type             VARCHAR(30)  NOT NULL                COMMENT '类型：CHANGE_SUBMITTED/CHANGE_TEACHER_PASSED/CHANGE_RESULT/WARNING',
  title            VARCHAR(120) NOT NULL                COMMENT '标题',
  content          VARCHAR(500)                         COMMENT '正文',
  ref_type         VARCHAR(20)                          COMMENT '关联对象类型：CHANGE/WARNING',
  ref_id           BIGINT                               COMMENT '关联对象 id',
  is_read          TINYINT      NOT NULL DEFAULT 0      COMMENT '1=已读',
  created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (id),
  KEY idx_noti_receiver (receiver_user_id, is_read),
  CONSTRAINT fk_noti_user FOREIGN KEY (receiver_user_id) REFERENCES sys_user (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='站内通知';

-- 6. 异动表：增加辅导员审核环节 + 状态改为三段式 -------------------------
ALTER TABLE student_status_change
  ADD COLUMN teacher_auditor   VARCHAR(50)  NULL COMMENT '辅导员审核人' AFTER reason,
  ADD COLUMN teacher_opinion   VARCHAR(255) NULL COMMENT '辅导员意见' AFTER teacher_auditor,
  ADD COLUMN teacher_audit_time DATETIME    NULL COMMENT '辅导员审核时间' AFTER teacher_opinion;

UPDATE student_status_change SET status = 'PENDING_AFFAIRS' WHERE status = 'PENDING';

-- 7. 教师数据：24 门课 → 24 名任课老师；12 个班 → 12 名辅导员 ------------
DELETE FROM sys_user WHERE username = 'teacher';   -- 旧版演示账号，改用工号登录

INSERT INTO teacher (teacher_no, name, gender, type, title, dept_id, phone) VALUES
  ('142800001', '陈立群', '男', 'COURSE', '副教授', 1, '13800000001'),
  ('142800002', '赵敏', '男', 'COURSE', '教授', 1, '13800000002'),
  ('142800003', '孙浩然', '女', 'COURSE', '助教', 2, '13800000003'),
  ('142800004', '周雅静', '男', 'COURSE', '讲师', 2, '13800000004'),
  ('142800005', '吴建平', '女', 'COURSE', '副教授', 3, '13800000005'),
  ('142800006', '郑晓东', '女', 'COURSE', '教授', 3, '13800000006'),
  ('142800007', '冯春梅', '男', 'COURSE', '助教', 2, '13800000007'),
  ('142800008', '蒋文博', '男', 'COURSE', '讲师', 2, '13800000008'),
  ('142800009', '韩雪', '女', 'COURSE', '副教授', 3, '13800000009'),
  ('142800010', '曹俊', '女', 'COURSE', '教授', 3, '13800000010'),
  ('142800011', '沈玉兰', '男', 'COURSE', '助教', 1, '13800000011'),
  ('142800012', '邓志强', '女', 'COURSE', '讲师', 1, '13800000012'),
  ('142800013', '许海燕', '男', 'COURSE', '副教授', 1, '13800000013'),
  ('142800014', '傅明', '男', 'COURSE', '教授', 1, '13800000014'),
  ('142800015', '彭丽', '女', 'COURSE', '助教', 2, '13800000015'),
  ('142800016', '吕振华', '男', 'COURSE', '讲师', 2, '13800000016'),
  ('142800017', '苏晴', '男', 'COURSE', '副教授', 3, '13800000017'),
  ('142800018', '卢伟', '女', 'COURSE', '教授', 3, '13800000018'),
  ('142800019', '蔡文静', '男', 'COURSE', '助教', 2, '13800000019'),
  ('142800020', '袁磊', '女', 'COURSE', '讲师', 2, '13800000020'),
  ('142800021', '高翔', '女', 'COURSE', '副教授', 3, '13800000021'),
  ('142800022', '何静怡', '男', 'COURSE', '教授', 3, '13800000022'),
  ('142800023', '林大伟', '男', 'COURSE', '助教', 1, '13800000023'),
  ('142800024', '罗秀英', '女', 'COURSE', '讲师', 1, '13800000024'),
  ('142800025', '刘教授', '男', 'COUNSELOR', '讲师', 1, '13900000025'),
  ('142800026', '王慧', '女', 'COUNSELOR', '讲师', 1, '13900000026'),
  ('142800027', '李强', '男', 'COUNSELOR', '讲师', 2, '13900000027'),
  ('142800028', '张敏', '女', 'COUNSELOR', '讲师', 2, '13900000028'),
  ('142800029', '陈刚', '男', 'COUNSELOR', '讲师', 3, '13900000029'),
  ('142800030', '杨帆', '女', 'COUNSELOR', '讲师', 3, '13900000030'),
  ('142800031', '徐丽', '男', 'COUNSELOR', '讲师', 2, '13900000031'),
  ('142800032', '朱建国', '女', 'COUNSELOR', '讲师', 2, '13900000032'),
  ('142800033', '胡月', '男', 'COUNSELOR', '讲师', 3, '13900000033'),
  ('142800034', '郭涛', '女', 'COUNSELOR', '讲师', 3, '13900000034'),
  ('142800035', '马丽娜', '男', 'COUNSELOR', '讲师', 1, '13900000035'),
  ('142800036', '董文', '女', 'COUNSELOR', '讲师', 1, '13900000036');

-- 8. 教师登录账号：用户名 = 工号，初始密码 123456，首登必须改密 ---------
INSERT INTO sys_user (username, password, real_name, role_code, must_change_password, teacher_id) VALUES
  ('142800001', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '陈立群', 'TEACHER', 1, 1),
  ('142800002', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '赵敏', 'TEACHER', 1, 2),
  ('142800003', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '孙浩然', 'TEACHER', 1, 3),
  ('142800004', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '周雅静', 'TEACHER', 1, 4),
  ('142800005', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '吴建平', 'TEACHER', 1, 5),
  ('142800006', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '郑晓东', 'TEACHER', 1, 6),
  ('142800007', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '冯春梅', 'TEACHER', 1, 7),
  ('142800008', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '蒋文博', 'TEACHER', 1, 8),
  ('142800009', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '韩雪', 'TEACHER', 1, 9),
  ('142800010', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '曹俊', 'TEACHER', 1, 10),
  ('142800011', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '沈玉兰', 'TEACHER', 1, 11),
  ('142800012', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '邓志强', 'TEACHER', 1, 12),
  ('142800013', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '许海燕', 'TEACHER', 1, 13),
  ('142800014', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '傅明', 'TEACHER', 1, 14),
  ('142800015', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '彭丽', 'TEACHER', 1, 15),
  ('142800016', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '吕振华', 'TEACHER', 1, 16),
  ('142800017', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '苏晴', 'TEACHER', 1, 17),
  ('142800018', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '卢伟', 'TEACHER', 1, 18),
  ('142800019', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '蔡文静', 'TEACHER', 1, 19),
  ('142800020', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '袁磊', 'TEACHER', 1, 20),
  ('142800021', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '高翔', 'TEACHER', 1, 21),
  ('142800022', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '何静怡', 'TEACHER', 1, 22),
  ('142800023', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '林大伟', 'TEACHER', 1, 23),
  ('142800024', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '罗秀英', 'TEACHER', 1, 24),
  ('142800025', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '刘教授', 'COUNSELOR', 1, 25),
  ('142800026', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '王慧', 'COUNSELOR', 1, 26),
  ('142800027', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '李强', 'COUNSELOR', 1, 27),
  ('142800028', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '张敏', 'COUNSELOR', 1, 28),
  ('142800029', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '陈刚', 'COUNSELOR', 1, 29),
  ('142800030', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '杨帆', 'COUNSELOR', 1, 30),
  ('142800031', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '徐丽', 'COUNSELOR', 1, 31),
  ('142800032', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '朱建国', 'COUNSELOR', 1, 32),
  ('142800033', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '胡月', 'COUNSELOR', 1, 33),
  ('142800034', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '郭涛', 'COUNSELOR', 1, 34),
  ('142800035', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '马丽娜', 'COUNSELOR', 1, 35),
  ('142800036', '$2a$10$GgxskcJDlerZg8nmTKdLeOHFdF6gpiZG3nldRUTE75nbG1rmKSXSK', '董文', 'COUNSELOR', 1, 36);

-- 9. 课程与辅导员绑定 -----------------------------------------------------
INSERT INTO course_teacher (course_id, teacher_id) VALUES
  (1, 1),
  (2, 2),
  (3, 3),
  (4, 4),
  (5, 5),
  (6, 6),
  (7, 7),
  (8, 8),
  (9, 9),
  (10, 10),
  (11, 11),
  (12, 12),
  (13, 13),
  (14, 14),
  (15, 15),
  (16, 16),
  (17, 17),
  (18, 18),
  (19, 19),
  (20, 20),
  (21, 21),
  (22, 22),
  (23, 23),
  (24, 24);

INSERT INTO class_advisor (class_id, teacher_id) VALUES
  (1, 25),
  (2, 26),
  (3, 27),
  (4, 28),
  (5, 29),
  (6, 30),
  (7, 31),
  (8, 32),
  (9, 33),
  (10, 34),
  (11, 35),
  (12, 36);

-- 10. 存量学生账号：首登需改密（完成注册） -------------------------------
UPDATE sys_user SET must_change_password = 1 WHERE role_code = 'STUDENT';

-- 完成。教师账号：任课老师 142800001~142800024，辅导员 142800025~142800036，初始密码均为 123456
