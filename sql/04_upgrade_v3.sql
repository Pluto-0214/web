-- =====================================================================
-- 云橙教务 · v3 升级脚本（留痕与策略：第 1 批）
-- 内容：成绩修改留痕表、预警处理留痕字段、密码策略字段（令牌版本、改密时间）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 04_upgrade_v3.sql
-- =====================================================================

USE edu_affairs;
SET NAMES utf8mb4;

-- 1. 成绩修改留痕 ----------------------------------------------------------
DROP TABLE IF EXISTS score_change_log;
CREATE TABLE score_change_log (
  id          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  score_id    BIGINT       NOT NULL                COMMENT '成绩记录',
  student_no  VARCHAR(20)  NOT NULL                COMMENT '学号（留档，防止学生删改后查不到）',
  course_name VARCHAR(100) NOT NULL                COMMENT '课程名',
  semester    VARCHAR(20)                          COMMENT '学期',
  old_score   DECIMAL(5,1)                         COMMENT '修改前总评（新增时为 null）',
  new_score   DECIMAL(5,1)                         COMMENT '修改后总评',
  action      VARCHAR(20)  NOT NULL                COMMENT '动作：UPDATE / CREATE / DELETE',
  operator    VARCHAR(50)  NOT NULL                COMMENT '操作人姓名',
  operator_id BIGINT                               COMMENT '操作人账号 id',
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '时间',
  PRIMARY KEY (id),
  KEY idx_scl_score (score_id),
  KEY idx_scl_operator (operator_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='成绩修改留痕';

-- 2. 预警处理留痕 ----------------------------------------------------------
ALTER TABLE warning_record
  ADD COLUMN handled_by VARCHAR(50) NULL COMMENT '处理人' AFTER status,
  ADD COLUMN handled_at DATETIME NULL COMMENT '处理时间' AFTER handled_by,
  ADD COLUMN handle_note VARCHAR(255) NULL COMMENT '处理说明' AFTER handled_at;

-- 3. 密码策略：令牌版本（改密后旧令牌失效）与最近改密时间 -----------------
ALTER TABLE sys_user
  ADD COLUMN password_changed_at DATETIME NULL COMMENT '最近一次修改/设置密码的时间' AFTER password;
ALTER TABLE sys_user
  ADD COLUMN token_version INT NOT NULL DEFAULT 0 COMMENT '令牌版本，改密后 +1 使旧令牌失效' AFTER password;

UPDATE sys_user SET password_changed_at = created_at WHERE password_changed_at IS NULL;

-- 4. 操作日志：增加业务操作留痕所需的索引 ---------------------------------
ALTER TABLE operation_log
  ADD INDEX idx_log_username (username),
  ADD INDEX idx_log_created (created_at);
