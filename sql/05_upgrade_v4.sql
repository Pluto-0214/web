-- =====================================================================
-- 云橙教务 · v4 升级脚本（第 3 批：成绩发布、多轮成绩、规则配置、预审申诉）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 05_upgrade_v4.sql
-- =====================================================================

USE edu_affairs;
SET NAMES utf8mb4;

-- 1. 成绩：发布标记 + 多轮成绩唯一键改为（学生+课程+学期+考试类型） --------
ALTER TABLE score
  ADD COLUMN published TINYINT NOT NULL DEFAULT 1 COMMENT '1=已发布（学生可见），0=未发布' AFTER exam_type,
  ADD COLUMN published_at DATETIME NULL COMMENT '发布时间' AFTER published;

-- 历史数据视为已发布；发布后才能被学生、学分、预警、毕业计算引用的规则，由程序保证
ALTER TABLE score ADD UNIQUE KEY uk_score_attempt (student_id, course_id, semester, exam_type);
-- 新索引建好后再删旧索引（旧索引被外键 fk_score_student 依赖，直接删会报 1553）
ALTER TABLE score DROP INDEX uk_score;

-- 2. 系统配置（预警规则阈值） -------------------------------------------------
DROP TABLE IF EXISTS system_config;
CREATE TABLE system_config (
  config_key   VARCHAR(60)  NOT NULL COMMENT '配置键',
  config_value VARCHAR(255) NOT NULL COMMENT '配置值',
  description  VARCHAR(255)          COMMENT '说明',
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (config_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统配置（规则阈值）';

INSERT INTO system_config (config_key, config_value, description) VALUES
  ('warning.fail-count', '2', '同一学期不及格课程数达到该值，触发成绩预警'),
  ('warning.credit-gap', '10', '已修学分比培养方案落后达到该值，触发学分预警');

-- 3. 毕业预审申诉 ------------------------------------------------------------
DROP TABLE IF EXISTS graduation_appeal;
CREATE TABLE graduation_appeal (
  id         BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  audit_id   BIGINT       NOT NULL                COMMENT '对应的预审结果',
  student_id BIGINT       NOT NULL                COMMENT '申诉学生',
  reason     VARCHAR(500) NOT NULL                COMMENT '申诉理由',
  status     VARCHAR(20)  NOT NULL DEFAULT '待处理' COMMENT '待处理/已受理/已驳回',
  reply      VARCHAR(500)                         COMMENT '院系教务回复',
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '提交时间',
  handled_by VARCHAR(50)                          COMMENT '处理人',
  handled_at DATETIME                             COMMENT '处理时间',
  PRIMARY KEY (id),
  KEY idx_ga_student (student_id),
  KEY idx_ga_status (status),
  CONSTRAINT fk_appeal_audit FOREIGN KEY (audit_id) REFERENCES graduation_audit (id),
  CONSTRAINT fk_appeal_student FOREIGN KEY (student_id) REFERENCES student (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='毕业预审申诉';
