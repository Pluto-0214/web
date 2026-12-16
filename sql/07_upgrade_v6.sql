-- =====================================================================
-- 云橙教务 · v6 升级脚本（第 5 批：异动附件、档案字段与脱敏、毕业/退学归档）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 07_upgrade_v6.sql
-- =====================================================================

USE edu_affairs;
SET NAMES utf8mb4;

-- 1. 学生档案扩展字段 + 归档标记 -------------------------------------------
ALTER TABLE student
  ADD COLUMN id_card        VARCHAR(18)  NULL COMMENT '身份证号（按角色脱敏显示）',
  ADD COLUMN address        VARCHAR(255) NULL COMMENT '家庭住址',
  ADD COLUMN guardian_name  VARCHAR(50)  NULL COMMENT '监护人姓名',
  ADD COLUMN guardian_phone VARCHAR(20)  NULL COMMENT '监护人电话',
  ADD COLUMN photo_path     VARCHAR(255) NULL COMMENT '照片文件（存服务器相对路径）',
  ADD COLUMN archived       TINYINT      NOT NULL DEFAULT 0 COMMENT '1=已归档（只读）',
  ADD COLUMN archived_at    DATETIME     NULL COMMENT '归档时间';

-- 2. 异动申请附件 ----------------------------------------------------------
DROP TABLE IF EXISTS change_attachment;
CREATE TABLE change_attachment (
  id           BIGINT       NOT NULL AUTO_INCREMENT,
  change_id    BIGINT       NOT NULL COMMENT '所属异动申请',
  file_name    VARCHAR(255) NOT NULL COMMENT '原始文件名',
  stored_name  VARCHAR(255) NOT NULL COMMENT '服务器存储名（UUID，避免路径穿越）',
  content_type VARCHAR(100)          COMMENT 'MIME 类型',
  file_size    BIGINT       NOT NULL DEFAULT 0 COMMENT '字节数',
  uploaded_by  VARCHAR(50)  NOT NULL COMMENT '上传人',
  uploaded_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_att_change (change_id),
  CONSTRAINT fk_att_change FOREIGN KEY (change_id) REFERENCES student_status_change (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='异动申请附件';

-- 3. 毕业 / 退学归档记录 ----------------------------------------------------
DROP TABLE IF EXISTS student_archive;
CREATE TABLE student_archive (
  id           BIGINT       NOT NULL AUTO_INCREMENT,
  student_id   BIGINT       NOT NULL,
  archive_type VARCHAR(20)  NOT NULL COMMENT '毕业 / 退学',
  reason       VARCHAR(255) NOT NULL COMMENT '归档原因/说明',
  archived_by  VARCHAR(50)  NOT NULL COMMENT '经办人',
  archived_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_archive_student (student_id),
  CONSTRAINT fk_archive_student FOREIGN KEY (student_id) REFERENCES student (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学生归档记录';
