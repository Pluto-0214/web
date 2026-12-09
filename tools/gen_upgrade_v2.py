# -*- coding: utf-8 -*-
"""生成 v2 升级脚本 sql/03_upgrade_v2.sql：
教师体系（任课老师 + 辅导员）、课程-教师、班级-辅导员、通知表、首登改密字段、三级审批字段。"""
import io

HASH = io.open(r"D:\JavaClass\Final_Project\tools\.hash.tmp", encoding="utf-8").read().strip()

COURSE_TEACHERS = [
    "陈立群", "赵敏", "孙浩然", "周雅静", "吴建平", "郑晓东", "冯春梅", "蒋文博",
    "韩雪", "曹俊", "沈玉兰", "邓志强", "许海燕", "傅明", "彭丽", "吕振华",
    "苏晴", "卢伟", "蔡文静", "袁磊", "高翔", "何静怡", "林大伟", "罗秀英",
]
COUNSELORS = [
    "刘教授", "王慧", "李强", "张敏", "陈刚", "杨帆",
    "徐丽", "朱建国", "胡月", "郭涛", "马丽娜", "董文",
]
START_NO = 142800001
TITLES = ["讲师", "副教授", "教授", "助教"]
# 专业 1/2 → 院系1；3/4 → 院系2；5/6 → 院系3
CLASS_DEPT = {1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 3, 7: 2, 8: 2, 9: 3, 10: 3, 11: 1, 12: 1}

lines = []
add = lines.append

add("-- =====================================================================")
add("-- 云橙教务 · v2 升级脚本（在 v1 的 01_schema.sql + 02_seed.sql 之后执行）")
add("-- 内容：教师体系、课程任课教师、班级辅导员、通知中心、首登改密、三级审批字段")
add("-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 03_upgrade_v2.sql")
add("-- =====================================================================")
add("")
add("USE edu_affairs;")
add("SET NAMES utf8mb4;")
add("")
add("-- 1. 用户表：首登改密标记 + 关联教师 -------------------------------------")
add("ALTER TABLE sys_user")
add("  ADD COLUMN must_change_password TINYINT NOT NULL DEFAULT 0 COMMENT '1=首次登录需修改密码' AFTER role_code,")
add("  ADD COLUMN teacher_id BIGINT NULL COMMENT '教师账号关联的教师记录' AFTER must_change_password;")
add("")
add("-- 2. 教师表 ---------------------------------------------------------------")
add("DROP TABLE IF EXISTS teacher;")
add("CREATE TABLE teacher (")
add("  id          BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',")
add("  teacher_no  VARCHAR(20) NOT NULL                COMMENT '工号（登录账号）',")
add("  name        VARCHAR(50) NOT NULL                COMMENT '姓名',")
add("  gender      VARCHAR(4)                          COMMENT '性别',")
add("  type        VARCHAR(20) NOT NULL                COMMENT '类型：COURSE=任课老师 / COUNSELOR=辅导员',")
add("  title       VARCHAR(30)                         COMMENT '职称',")
add("  dept_id     BIGINT                              COMMENT '所属院系',")
add("  phone       VARCHAR(20)                         COMMENT '联系电话',")
add("  status      TINYINT     NOT NULL DEFAULT 1      COMMENT '1=在职 / 0=停用',")
add("  created_at  DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',")
add("  PRIMARY KEY (id),")
add("  UNIQUE KEY uk_teacher_no (teacher_no),")
add("  KEY idx_teacher_type (type),")
add("  CONSTRAINT fk_teacher_dept FOREIGN KEY (dept_id) REFERENCES department (id)")
add(") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='教师表（任课老师与辅导员）';")
add("")
add("-- 3. 课程-任课教师（一门课一名任课老师）----------------------------------")
add("DROP TABLE IF EXISTS course_teacher;")
add("CREATE TABLE course_teacher (")
add("  id         BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键',")
add("  course_id  BIGINT NOT NULL                COMMENT '课程',")
add("  teacher_id BIGINT NOT NULL                COMMENT '任课教师',")
add("  PRIMARY KEY (id),")
add("  UNIQUE KEY uk_ct_course (course_id),")
add("  KEY idx_ct_teacher (teacher_id),")
add("  CONSTRAINT fk_ct_course FOREIGN KEY (course_id) REFERENCES course (id),")
add("  CONSTRAINT fk_ct_teacher FOREIGN KEY (teacher_id) REFERENCES teacher (id)")
add(") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程任课教师';")
add("")
add("-- 4. 班级-辅导员（一个班一名辅导员）--------------------------------------")
add("DROP TABLE IF EXISTS class_advisor;")
add("CREATE TABLE class_advisor (")
add("  id         BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键',")
add("  class_id   BIGINT NOT NULL                COMMENT '班级',")
add("  teacher_id BIGINT NOT NULL                COMMENT '辅导员',")
add("  PRIMARY KEY (id),")
add("  UNIQUE KEY uk_ca_class (class_id),")
add("  KEY idx_ca_teacher (teacher_id),")
add("  CONSTRAINT fk_ca_class FOREIGN KEY (class_id) REFERENCES class_info (id),")
add("  CONSTRAINT fk_ca_teacher FOREIGN KEY (teacher_id) REFERENCES teacher (id)")
add(") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='班级辅导员';")
add("")
add("-- 5. 通知表 ---------------------------------------------------------------")
add("DROP TABLE IF EXISTS notification;")
add("CREATE TABLE notification (")
add("  id               BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',")
add("  receiver_user_id BIGINT       NOT NULL                COMMENT '接收人（用户 id）',")
add("  type             VARCHAR(30)  NOT NULL                COMMENT '类型：CHANGE_SUBMITTED/CHANGE_TEACHER_PASSED/CHANGE_RESULT/WARNING',")
add("  title            VARCHAR(120) NOT NULL                COMMENT '标题',")
add("  content          VARCHAR(500)                         COMMENT '正文',")
add("  ref_type         VARCHAR(20)                          COMMENT '关联对象类型：CHANGE/WARNING',")
add("  ref_id           BIGINT                               COMMENT '关联对象 id',")
add("  is_read          TINYINT      NOT NULL DEFAULT 0      COMMENT '1=已读',")
add("  created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',")
add("  PRIMARY KEY (id),")
add("  KEY idx_noti_receiver (receiver_user_id, is_read),")
add("  CONSTRAINT fk_noti_user FOREIGN KEY (receiver_user_id) REFERENCES sys_user (id)")
add(") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='站内通知';")
add("")
add("-- 6. 异动表：增加辅导员审核环节 + 状态改为三段式 -------------------------")
add("ALTER TABLE student_status_change")
add("  ADD COLUMN teacher_auditor   VARCHAR(50)  NULL COMMENT '辅导员审核人' AFTER reason,")
add("  ADD COLUMN teacher_opinion   VARCHAR(255) NULL COMMENT '辅导员意见' AFTER teacher_auditor,")
add("  ADD COLUMN teacher_audit_time DATETIME    NULL COMMENT '辅导员审核时间' AFTER teacher_opinion;")
add("")
add("UPDATE student_status_change SET status = 'PENDING_AFFAIRS' WHERE status = 'PENDING';")
add("")
add("-- 7. 教师数据：24 门课 → 24 名任课老师；12 个班 → 12 名辅导员 ------------")
add("DELETE FROM sys_user WHERE username = 'teacher';   -- 旧版演示账号，改用工号登录")
add("")

values = []
for i, name in enumerate(COURSE_TEACHERS, start=1):
    no = START_NO + i - 1
    dept = CLASS_DEPT.get(((i - 1) % 12) + 1, 1)
    title = TITLES[i % len(TITLES)]
    gender = "女" if i % 3 == 0 or i % 5 == 0 else "男"
    values.append(f"('{no}', '{name}', '{gender}', 'COURSE', '{title}', {dept}, '1380000{no % 10000:04d}')")

counselor_rows = []
for j, name in enumerate(COUNSELORS, start=1):
    no = START_NO + len(COURSE_TEACHERS) + j - 1
    dept = CLASS_DEPT.get(j, 1)
    gender = "女" if j % 2 == 0 else "男"
    values.append(f"('{no}', '{name}', '{gender}', 'COUNSELOR', '讲师', {dept}, '1390000{no % 10000:04d}')")
    counselor_rows.append((no, name, j))

add("INSERT INTO teacher (teacher_no, name, gender, type, title, dept_id, phone) VALUES")
add(",\n".join("  " + v for v in values) + ";")
add("")

# 账号
users = []
for i, name in enumerate(COURSE_TEACHERS, start=1):
    no = START_NO + i - 1
    users.append(f"('{no}', '{HASH}', '{name}', 'TEACHER', 1, {i})")
for no, name, _ in counselor_rows:
    idx = len(COURSE_TEACHERS) + (no - START_NO - len(COURSE_TEACHERS) + 1)
    users.append(f"('{no}', '{HASH}', '{name}', 'COUNSELOR', 1, {idx})")

add("-- 8. 教师登录账号：用户名 = 工号，初始密码 123456，首登必须改密 ---------")
add("INSERT INTO sys_user (username, password, real_name, role_code, must_change_password, teacher_id) VALUES")
add(",\n".join("  " + u for u in users) + ";")
add("")

add("-- 9. 课程与辅导员绑定 -----------------------------------------------------")
ct = [f"({i}, {i})" for i in range(1, len(COURSE_TEACHERS) + 1)]
add("INSERT INTO course_teacher (course_id, teacher_id) VALUES")
add(",\n".join("  " + v for v in ct) + ";")
add("")

ca = []
for k, (no, name, class_id) in enumerate(counselor_rows, start=1):
    teacher_id = len(COURSE_TEACHERS) + k
    ca.append(f"({class_id}, {teacher_id})")
add("INSERT INTO class_advisor (class_id, teacher_id) VALUES")
add(",\n".join("  " + v for v in ca) + ";")
add("")

add("-- 10. 存量学生账号：首登需改密（完成注册） -------------------------------")
add("UPDATE sys_user SET must_change_password = 1 WHERE role_code = 'STUDENT';")
add("")
add("-- 完成。教师账号：任课老师 142800001~142800024，辅导员 142800025~142800036，初始密码均为 123456")

io.open(r"D:\JavaClass\Final_Project\sql\03_upgrade_v2.sql", "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("已生成 sql/03_upgrade_v2.sql，教师", len(values), "人")
