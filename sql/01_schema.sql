-- =====================================================================
-- 云橙教务 · 数据库结构脚本（MySQL 8.x）
-- 说明：本脚本可在空库上一次执行完毕，对应验收标准「数据库脚本可一键重建」
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 01_schema.sql
-- =====================================================================

SET NAMES utf8mb4;
CREATE DATABASE IF NOT EXISTS edu_affairs DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE edu_affairs;
SET FOREIGN_KEY_CHECKS = 0;

-- ---------------------------------------------------------------------
-- 1. 用户表：登录账号与角色。role_code 作为角色标识（简化 RBAC）
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS sys_user;
CREATE TABLE sys_user (
  id          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  username    VARCHAR(50)  NOT NULL                COMMENT '登录账号（唯一）',
  password    VARCHAR(100) NOT NULL                COMMENT 'BCrypt 加密后的密码',
  real_name   VARCHAR(50)  NOT NULL                COMMENT '真实姓名',
  role_code   VARCHAR(20)  NOT NULL                COMMENT '角色：ADMIN/AFFAIRS/TEACHER/STUDENT',
  status      TINYINT      NOT NULL DEFAULT 1      COMMENT '状态：1 启用，0 禁用',
  fail_count  INT          NOT NULL DEFAULT 0      COMMENT '连续登录失败次数',
  lock_until  DATETIME     NULL                    COMMENT '锁定截止时间',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_user_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- ---------------------------------------------------------------------
-- 2. 院系表
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS department;
CREATE TABLE department (
  id        BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
  dept_code VARCHAR(20) NOT NULL                COMMENT '院系编码',
  dept_name VARCHAR(50) NOT NULL                COMMENT '院系名称',
  PRIMARY KEY (id),
  UNIQUE KEY uk_dept_code (dept_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='院系表';

-- ---------------------------------------------------------------------
-- 3. 专业表：属于某个院系（n:1）
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS major;
CREATE TABLE major (
  id         BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
  major_code VARCHAR(20) NOT NULL                COMMENT '专业编码',
  major_name VARCHAR(50) NOT NULL                COMMENT '专业名称',
  dept_id    BIGINT      NOT NULL                COMMENT '所属院系',
  duration   INT         NOT NULL DEFAULT 4      COMMENT '学制（年）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_major_code (major_code),
  KEY idx_major_dept (dept_id),
  CONSTRAINT fk_major_dept FOREIGN KEY (dept_id) REFERENCES department (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='专业表';

-- ---------------------------------------------------------------------
-- 4. 班级表：属于某个专业（n:1）
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS class_info;
CREATE TABLE class_info (
  id         BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
  class_name VARCHAR(50) NOT NULL                COMMENT '班级名称',
  major_id   BIGINT      NOT NULL                COMMENT '所属专业',
  grade      INT         NOT NULL                COMMENT '年级（入学年份）',
  counselor  VARCHAR(50)                         COMMENT '辅导员',
  PRIMARY KEY (id),
  KEY idx_class_major (major_id),
  CONSTRAINT fk_class_major FOREIGN KEY (major_id) REFERENCES major (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='班级表';

-- ---------------------------------------------------------------------
-- 5. 学生表：学籍档案主表。status 为学籍状态，异动审批通过后由系统回写
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS student;
CREATE TABLE student (
  id          BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
  user_id     BIGINT      NULL                    COMMENT '关联登录账号（可为空）',
  student_no  VARCHAR(20) NOT NULL                COMMENT '学号（唯一）',
  name        VARCHAR(50) NOT NULL                COMMENT '姓名',
  gender      VARCHAR(4)  NOT NULL                COMMENT '性别：男/女',
  class_id    BIGINT      NOT NULL                COMMENT '所属班级',
  enroll_year INT         NOT NULL                COMMENT '入学年份',
  status      VARCHAR(20) NOT NULL DEFAULT '在读' COMMENT '学籍状态：在读/休学/转专业/退学/毕业',
  phone       VARCHAR(20)                         COMMENT '联系电话',
  email       VARCHAR(64)                         COMMENT '邮箱',
  PRIMARY KEY (id),
  UNIQUE KEY uk_student_no (student_no),
  KEY idx_student_class (class_id),
  CONSTRAINT fk_student_class FOREIGN KEY (class_id) REFERENCES class_info (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学生表（学籍档案）';

-- ---------------------------------------------------------------------
-- 6. 课程表
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS course;
CREATE TABLE course (
  id          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  course_no   VARCHAR(20)  NOT NULL                COMMENT '课程编码（唯一）',
  course_name VARCHAR(80)  NOT NULL                COMMENT '课程名称',
  credit      DECIMAL(3,1) NOT NULL                COMMENT '学分',
  course_type VARCHAR(10)  NOT NULL                COMMENT '课程性质：必修/选修',
  PRIMARY KEY (id),
  UNIQUE KEY uk_course_no (course_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程表';

-- ---------------------------------------------------------------------
-- 7. 培养方案表：某专业某年级的毕业学分要求
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS training_plan;
CREATE TABLE training_plan (
  id              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  plan_name       VARCHAR(80)  NOT NULL                COMMENT '方案名称',
  major_id        BIGINT       NOT NULL                COMMENT '适用专业',
  grade           INT          NOT NULL                COMMENT '适用年级',
  total_credit    DECIMAL(5,1) NOT NULL                COMMENT '毕业总学分要求',
  required_credit DECIMAL(5,1) NOT NULL                COMMENT '必修学分要求',
  elective_credit DECIMAL(5,1) NOT NULL                COMMENT '选修学分要求',
  min_gpa         DECIMAL(3,2) NOT NULL DEFAULT 2.00   COMMENT '毕业最低平均绩点',
  PRIMARY KEY (id),
  KEY idx_plan_major (major_id),
  CONSTRAINT fk_plan_major FOREIGN KEY (major_id) REFERENCES major (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='培养方案表';

-- ---------------------------------------------------------------------
-- 8. 方案课程表：培养方案与课程的多对多拆解表
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS plan_course;
CREATE TABLE plan_course (
  id          BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
  plan_id     BIGINT      NOT NULL                COMMENT '培养方案',
  course_id   BIGINT      NOT NULL                COMMENT '课程',
  course_type VARCHAR(10) NOT NULL                COMMENT '在方案中的性质：必修/选修',
  semester_no INT         NOT NULL                COMMENT '建议修读学期序号',
  PRIMARY KEY (id),
  UNIQUE KEY uk_plan_course (plan_id, course_id),
  KEY idx_pc_course (course_id),
  CONSTRAINT fk_pc_plan FOREIGN KEY (plan_id) REFERENCES training_plan (id),
  CONSTRAINT fk_pc_course FOREIGN KEY (course_id) REFERENCES course (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='培养方案课程表';

-- ---------------------------------------------------------------------
-- 9. 成绩表：只记录已通过的课程成绩参与学分统计
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS score;
CREATE TABLE score (
  id          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  student_id  BIGINT       NOT NULL                COMMENT '学生',
  course_id   BIGINT       NOT NULL                COMMENT '课程',
  semester    VARCHAR(20)  NOT NULL                COMMENT '学期，如 2024-2025-1',
  total_score DECIMAL(5,1) NOT NULL                COMMENT '总评成绩（百分制）',
  grade_point DECIMAL(3,2) NOT NULL                COMMENT '绩点 =（总评-50）/10，低于 60 记 0',
  is_pass     TINYINT      NOT NULL                COMMENT '是否及格：1 是，0 否',
  exam_type   VARCHAR(10)  NOT NULL DEFAULT '正考' COMMENT '考试类型：正考/补考/重修',
  PRIMARY KEY (id),
  UNIQUE KEY uk_score (student_id, course_id, semester),
  KEY idx_score_course (course_id),
  CONSTRAINT fk_score_student FOREIGN KEY (student_id) REFERENCES student (id),
  CONSTRAINT fk_score_course FOREIGN KEY (course_id) REFERENCES course (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='成绩表';

-- ---------------------------------------------------------------------
-- 10. 学籍异动表：核心状态机 DRAFT→PENDING→APPROVED/REJECTED→ARCHIVED
--     version 字段用于乐观锁，防止两名教务同时审批同一单据
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS student_status_change;
CREATE TABLE student_status_change (
  id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  student_id    BIGINT       NOT NULL                COMMENT '申请学生',
  change_type   VARCHAR(20)  NOT NULL                COMMENT '异动类型：休学/复学/转专业/退学',
  reason        VARCHAR(255) NOT NULL                COMMENT '申请原因',
  status        VARCHAR(20)  NOT NULL DEFAULT 'DRAFT' COMMENT '状态：DRAFT/PENDING/APPROVED/REJECTED/ARCHIVED',
  apply_time    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '提交时间',
  audit_by      VARCHAR(50)                          COMMENT '审核人',
  audit_opinion VARCHAR(255)                         COMMENT '审核意见（驳回时必填）',
  audit_time    DATETIME                             COMMENT '审核时间',
  archive_time  DATETIME                             COMMENT '归档时间',
  version       INT          NOT NULL DEFAULT 0      COMMENT '乐观锁版本号',
  PRIMARY KEY (id),
  KEY idx_sc_student (student_id),
  KEY idx_sc_status (status),
  CONSTRAINT fk_sc_student FOREIGN KEY (student_id) REFERENCES student (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学籍异动申请表';

-- ---------------------------------------------------------------------
-- 11. 毕业审核结果表：批量预审的结果快照
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS graduation_audit;
CREATE TABLE graduation_audit (
  id          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  student_id  BIGINT       NOT NULL                COMMENT '学生',
  plan_id     BIGINT       NOT NULL                COMMENT '依据的培养方案',
  result      VARCHAR(10)  NOT NULL                COMMENT '结论：PASS/FAIL',
  fail_reason VARCHAR(255)                         COMMENT '未通过原因明细',
  total_credit DECIMAL(5,1)                        COMMENT '已修学分',
  gpa         DECIMAL(3,2)                         COMMENT '平均绩点',
  audit_time  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '审核时间',
  PRIMARY KEY (id),
  KEY idx_ga_student (student_id),
  CONSTRAINT fk_ga_student FOREIGN KEY (student_id) REFERENCES student (id),
  CONSTRAINT fk_ga_plan FOREIGN KEY (plan_id) REFERENCES training_plan (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='毕业审核结果表';

-- ---------------------------------------------------------------------
-- 12. 学业预警表
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS warning_record;
CREATE TABLE warning_record (
  id           BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  student_id   BIGINT       NOT NULL                COMMENT '学生',
  semester     VARCHAR(20)  NOT NULL                COMMENT '预警学期',
  warning_type VARCHAR(20)  NOT NULL                COMMENT '预警类型：成绩预警/学分预警',
  detail       VARCHAR(255) NOT NULL                COMMENT '预警说明',
  status       VARCHAR(10)  NOT NULL DEFAULT '未处理' COMMENT '处理状态：未处理/已处理',
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '生成时间',
  PRIMARY KEY (id),
  KEY idx_wr_student (student_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学业预警表';

-- ---------------------------------------------------------------------
-- 13. 操作日志表
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS operation_log;
CREATE TABLE operation_log (
  id         BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  username   VARCHAR(50)  NOT NULL                COMMENT '操作人',
  action     VARCHAR(50)  NOT NULL                COMMENT '动作：登录/审批/预审/导出',
  detail     VARCHAR(255)                         COMMENT '动作详情',
  ip         VARCHAR(50)                          COMMENT '来源 IP',
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '发生时间',
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='操作日志表';

SET FOREIGN_KEY_CHECKS = 1;
