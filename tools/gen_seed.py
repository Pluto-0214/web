# -*- coding: utf-8 -*-
"""生成演示种子数据 02_seed.sql（确定性，每次生成结果一致）"""
import random, io, os

random.seed(42)

SURNAMES = "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜戚谢邹喻柏水窦章云苏潘葛奚范彭郎鲁韦昌马苗凤花方俞任袁柳"
GIVEN = ["雨桐","思远","子涵","嘉怡","一鸣","沐阳","若曦","晨曦","浩然","梓萱",
         "明轩","欣怡","天成","静怡","宇航","梦琪","俊杰","诗涵","晨阳","佳琪",
         "亦凡","安然","书瑶","子墨","可欣","博文","语彤","睿泽","清越","念之"]

DEPT = [
    (1, "D01", "计算机与人工智能学院"),
    (2, "D02", "数字媒体与创意设计学院"),
    (3, "D03", "经济管理学院"),
]

# (id, code, name, dept_id, duration)
MAJOR = [
    (1, "01", "计算机科学与技术", 1, 4),
    (2, "02", "软件工程", 1, 4),
    (3, "03", "数字媒体技术", 2, 4),
    (4, "04", "视觉传达设计", 2, 4),
    (5, "05", "电子商务", 3, 4),
    (6, "06", "会计学", 3, 4),
]

COURSES = [
    (1,  "C001", "高等数学",       4.0, "必修"),
    (2,  "C002", "大学英语",       3.0, "必修"),
    (3,  "C003", "程序设计基础",   4.0, "必修"),
    (4,  "C004", "数据结构",       4.0, "必修"),
    (5,  "C005", "数据库原理",     3.0, "必修"),
    (6,  "C006", "计算机网络",     3.0, "必修"),
    (7,  "C007", "操作系统",       3.5, "必修"),
    (8,  "C008", "软件工程导论",   2.5, "必修"),
    (9,  "C009", "面向对象程序设计", 3.5, "必修"),
    (10, "C010", "Web 应用开发",   3.0, "必修"),
    (11, "C011", "数字媒体概论",   2.5, "必修"),
    (12, "C012", "设计基础",       3.0, "必修"),
    (13, "C013", "电子商务概论",   2.5, "必修"),
    (14, "C014", "管理学原理",     3.0, "必修"),
    (15, "C015", "会计学原理",     3.5, "必修"),
    (16, "C016", "线性代数",       3.0, "必修"),
    (17, "C017", "人工智能导论",   2.5, "选修"),
    (18, "C018", "移动应用开发",   2.5, "选修"),
    (19, "C019", "三维建模",       2.0, "选修"),
    (20, "C020", "交互设计",       2.0, "选修"),
    (21, "C021", "数据可视化",     2.5, "选修"),
    (22, "C022", "网络营销",       2.0, "选修"),
    (23, "C023", "财务管理",       2.5, "选修"),
    (24, "C024", "大数据分析",     3.0, "选修"),
]

# 每个专业的 10 门方案课程（6 必修 + 4 选修）
MAJOR_PLAN = {
    1: [1, 2, 3, 4, 5, 10, 17, 18, 21, 24],
    2: [1, 2, 8, 9, 5, 10, 17, 18, 20, 24],
    3: [2, 11, 12, 19, 20, 21, 10, 6, 17, 24],
    4: [2, 12, 20, 19, 21, 11, 10, 17, 3, 24],
    5: [1, 2, 13, 14, 22, 23, 21, 10, 24, 8],
    6: [1, 2, 15, 14, 23, 13, 16, 24, 21, 8],
}

CLASSES = []
CLASS_NAME = {1: "计科", 2: "软工", 3: "数媒", 4: "视觉", 5: "电商", 6: "会计"}
cid = 1
for m in MAJOR:
    for grade in (2023, 2024):
        CLASSES.append((cid, f"{CLASS_NAME[m[0]]}{str(grade)[2:]}01班", m[0], grade))
        cid += 1

COUNSELORS = ["李慧", "王振宇", "张晓琳", "陈立", "周敏", "赵鹏"]

def esc(s):
    return s.replace("'", "''")

out = []
w = out.append

w("-- =====================================================================")
w("-- 云橙教务 · 演示种子数据（由 tools/gen_seed.py 自动生成，可直接重跑覆盖）")
w("-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 02_seed.sql")
w("-- =====================================================================")
w("SET NAMES utf8mb4;")
w("USE edu_affairs;")
w("SET FOREIGN_KEY_CHECKS = 0;")
for t in ["operation_log", "warning_record", "graduation_audit", "student_status_change",
          "score", "plan_course", "training_plan", "student", "class_info", "major",
          "department", "course", "sys_user"]:
    w(f"TRUNCATE TABLE {t};")
w("SET FOREIGN_KEY_CHECKS = 1;")
w("")

# ---------------- 用户 ----------------
w("-- 登录账号：统一初始密码 123456（BCrypt 存储）")
w("INSERT INTO sys_user (id, username, password, real_name, role_code, status) VALUES")
users = []
users.append((1, "admin", "{{BCRYPT}}", "系统管理员", "ADMIN"))
users.append((2, "affairs", "{{BCRYPT}}", "院系教务-王老师", "AFFAIRS"))
users.append((3, "teacher", "{{BCRYPT}}", "刘教授", "TEACHER"))
rows = [f"({i}, '{u}', '{p}', '{n}', '{r}', 1)" for (i, u, p, n, r) in users]
w(",\n".join(rows) + ";")
w("")

# ---------------- 院系 / 专业 / 班级 ----------------
w("-- 院系")
w("INSERT INTO department (id, dept_code, dept_name) VALUES")
w(",\n".join([f"({d[0]}, '{d[1]}', '{d[2]}')" for d in DEPT]) + ";")
w("")
w("-- 专业")
w("INSERT INTO major (id, major_code, major_name, dept_id, duration) VALUES")
w(",\n".join([f"({m[0]}, '{m[1]}', '{m[2]}', {m[3]}, {m[4]})" for m in MAJOR]) + ";")
w("")
w("-- 班级")
w("INSERT INTO class_info (id, class_name, major_id, grade, counselor) VALUES")
rows = []
for i, (iid, name, mid, grade) in enumerate(CLASSES):
    rows.append(f"({iid}, '{name}', {mid}, {grade}, '{COUNSELORS[i % len(COUNSELORS)]}')")
w(",\n".join(rows) + ";")
w("")

# ---------------- 课程 ----------------
w("-- 课程")
w("INSERT INTO course (id, course_no, course_name, credit, course_type) VALUES")
w(",\n".join([f"({c[0]}, '{c[1]}', '{c[2]}', {c[3]}, '{c[4]}')" for c in COURSES]) + ";")
w("")

# ---------------- 培养方案 ----------------
plans = []
pc_rows = []
pid = 1
for m in MAJOR:
    for grade in (2023, 2024):
        courses = MAJOR_PLAN[m[0]]
        total = sum(c[3] for c in COURSES if c[0] in courses)
        req = sum(c[3] for c in COURSES if c[0] in courses and c[4] == "必修")
        ele = round(total - req, 1)
        plans.append((pid, f"{grade}级{m[2]}专业培养方案", m[0], grade, total, req, ele, 2.0))
        for idx, cid_ in enumerate(courses):
            c = [x for x in COURSES if x[0] == cid_][0]
            pc_rows.append((pid, cid_, c[4], min(idx // 2 + 1, 4)))
        pid += 1

w("-- 培养方案")
w("INSERT INTO training_plan (id, plan_name, major_id, grade, total_credit, required_credit, elective_credit, min_gpa) VALUES")
w(",\n".join([f"({p[0]}, '{p[1]}', {p[2]}, {p[3]}, {p[4]}, {p[5]}, {p[6]}, {p[7]})" for p in plans]) + ";")
w("")
w("-- 方案课程（多对多拆解）")
w("INSERT INTO plan_course (plan_id, course_id, course_type, semester_no) VALUES")
w(",\n".join([f"({r[0]}, {r[1]}, '{r[2]}', {r[3]})" for r in pc_rows]) + ";")
w("")

# ---------------- 学生 ----------------
used_names = set()
students = []       # (id, user_id, no, name, gender, class_id, year, status, phone, email)
sid = 1
user_id = 10
demo_user_for_student = {}
for (class_id, class_name, major_id, grade) in CLASSES:
    for seq in range(1, 11):
        while True:
            name = random.choice(SURNAMES) + random.choice(GIVEN)
            if name not in used_names:
                used_names.add(name)
                break
        no = f"{grade}{MAJOR[major_id-1][1]}{class_id - (0 if major_id==1 else (major_id-1)*2):02d}{seq:02d}"
        gender = "男" if random.random() < 0.55 else "女"
        phone = "1" + random.choice("3579") + "".join(str(random.randint(0, 9)) for _ in range(9))
        email = f"{no}@stu.scmc.edu.cn"
        login_uid = None
        if sid <= 6:  # 前 6 名学生配备可登录账号
            login_uid = user_id
            demo_user_for_student[sid] = user_id
            users.append((user_id, no, "{{BCRYPT}}", name, "STUDENT"))
            user_id += 1
        students.append((sid, login_uid, no, name, gender, class_id, grade, "在读", phone, email))
        sid += 1

# 上面第 6 行因为 users 已写过，这里重新补写学生账号
w("-- 学生登录账号（学号即账号，密码同为 123456）")
rows = []
for u in users[3:]:
    if len(u) == 5:
        rows.append(f"({u[0]}, '{u[1]}', '{u[2]}', '{u[3]}', '{u[4]}', 1)")
if rows:
    w("INSERT INTO sys_user (id, username, password, real_name, role_code, status) VALUES")
    w(",\n".join(rows) + ";")
w("")

w("-- 学生学籍档案（120 人，覆盖 12 个班级）")
rows = []
for s in students:
    uid = "NULL" if s[1] is None else str(s[1])
    rows.append(f"({s[0]}, {uid}, '{s[2]}', '{s[3]}', '{s[4]}', {s[5]}, {s[6]}, '{s[7]}', '{s[8]}', '{s[9]}')")
w("INSERT INTO student (id, user_id, student_no, name, gender, class_id, enroll_year, status, phone, email) VALUES")
w(",\n".join(rows) + ";")
w("")

# ---------------- 成绩 ----------------
SEM_OF_NO = {1: "{y}-{y1}-1", 2: "{y}-{y1}-2", 3: "{y1}-{y2}-1", 4: "{y1}-{y2}-2"}
scores = []
for s in students:
    major_id = [c[2] for c in CLASSES if c[0] == s[5]][0]
    grade = s[6]
    plan_courses = [(r[1], r[2], r[3]) for r in pc_rows
                    if r[0] == [p[0] for p in plans if p[2] == major_id and p[3] == grade][0]]
    # 大四/大三学生：方案内课程全部修读。
    # 为了演示更真实，把学生分成两档：约 12% 的“学业困难”学生不及格率高，
    # 其余学生正常，这样毕业预审既有人通过、也有人被卡住。
    fail_rate = 0.35 if random.random() < 0.12 else 0.03
    take = plan_courses
    for (cid_, ctype, sem_no) in take:
        y = grade
        y1, y2 = y + 1, y + 2
        sem = SEM_OF_NO[min(sem_no, 4)].format(y=y, y1=y1, y2=y2)
        score = max(35, min(99, round(random.gauss(79, 9), 1)))
        if random.random() < fail_rate:
            score = round(random.uniform(38, 59), 1)
        gp = round(max(0.0, (score - 50) / 10), 1) if score >= 60 else 0.0
        scores.append((s[0], cid_, sem, score, gp, 1 if score >= 60 else 0,
                       "正考" if score >= 60 or random.random() < 0.7 else "补考"))

w("-- 成绩（覆盖率约 80%，用于演示学分进度与毕业审核）")
w("INSERT INTO score (student_id, course_id, semester, total_score, grade_point, is_pass, exam_type) VALUES")
chunks = []
for i, sc in enumerate(scores):
    chunks.append(f"({sc[0]}, {sc[1]}, '{sc[2]}', {sc[3]}, {sc[4]}, {sc[5]}, '{sc[6]}')")
w(",\n".join(chunks) + ";")
w("")

# ---------------- 学籍异动 ----------------
CHANGE_TYPES = [("休学", "因身体原因需休学一年进行治疗", "APPROVED"),
                ("复学", "休学期满申请复学", "PENDING"),
                ("转专业", "对数字媒体技术更感兴趣，申请转入", "REJECTED"),
                ("退学", "个人原因申请退学", "ARCHIVED"),
                ("休学", "参军入伍，申请保留学籍", "APPROVED"),
                ("转专业", "希望转入软件工程专业", "PENDING"),
                ("复学", "病愈复学", "DRAFT"),
                ("休学", "家庭原因申请休学", "REJECTED"),
                ("转专业", "对会计学专业更感兴趣", "APPROVED"),
                ("退学", "创业申请退学", "PENDING"),
                ("休学", "出国交流一学期，申请休学", "ARCHIVED"),
                ("复学", "交流结束申请复学", "PENDING"),
                ("转专业", "希望转入视觉传达设计专业", "DRAFT"),
                ("休学", "心理调整需要，申请休学", "APPROVED")]

w("-- 学籍异动：覆盖 5 种状态，用于演示审批状态机")
w("INSERT INTO student_status_change (student_id, change_type, reason, status, apply_time, audit_by, audit_opinion, audit_time, archive_time, version) VALUES")
rows = []
for i, (ctype, reason, status) in enumerate(CHANGE_TYPES):
    stu = students[i * 7 % len(students)]
    apply_t = f"2026-11-{10 + i % 12:02d} 09:{10 + i:02d}:00"
    audit_by = "'院系教务-王老师'" if status in ("APPROVED", "REJECTED", "ARCHIVED") else "NULL"
    if status == "REJECTED":
        opinion = f"'{ctype}材料不完整，请补充相关证明后重新提交'"
    elif status in ("APPROVED", "ARCHIVED"):
        opinion = "'材料齐全，同意申请'"
    else:
        opinion = "NULL"
    audit_t = f"'2026-11-{12 + i % 10:02d} 15:00:00'" if status in ("APPROVED", "REJECTED", "ARCHIVED") else "NULL"
    archive_t = f"'2026-11-{14 + i % 8:02d} 10:00:00'" if status == "ARCHIVED" else "NULL"
    rows.append(f"({stu[0]}, '{ctype}', '{reason}', '{status}', '{apply_t}', {audit_by}, {opinion}, {audit_t}, {archive_t}, 0)")
w(",\n".join(rows) + ";")
w("")

# 已通过的休学/转专业/退学同步到学籍状态
w("-- 已通过审批的异动同步学籍状态")
for i, (ctype, reason, status) in enumerate(CHANGE_TYPES):
    if status in ("APPROVED", "ARCHIVED"):
        stu = students[i * 7 % len(students)]
        target = {"休学": "休学", "转专业": "转专业", "退学": "退学", "复学": "在读"}[ctype]
        w(f"UPDATE student SET status = '{target}' WHERE id = {stu[0]};")
w("")

# ---------------- 学业预警 ----------------
w("-- 学业预警（按“学期挂科≥2 门”规则预置若干条）")
fail_cnt = {}
for sc in scores:
    if sc[5] == 0:
        fail_cnt[(sc[0], sc[2])] = fail_cnt.get((sc[0], sc[2]), 0) + 1
rows = []
n = 0
for (stu_id, sem), cnt in sorted(fail_cnt.items()):
    if cnt >= 2 and n < 14:
        rows.append(f"({stu_id}, '{sem}', '成绩预警', '该学期有 {cnt} 门课程未通过，请及时参加补考', '未处理')")
        n += 1
if rows:
    w("INSERT INTO warning_record (student_id, semester, warning_type, detail, status) VALUES")
    w(",\n".join(rows) + ";")
w("")

w("-- 演示结束")

dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sql", "02_seed.sql")
with io.open(dst, "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("wrote", os.path.abspath(dst), "students:", len(students), "scores:", len(scores))
