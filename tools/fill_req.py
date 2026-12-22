# -*- coding: utf-8 -*-
"""按方向二（学籍学业治理）填充《需求说明书》模板。"""
import os
import sys

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, Inches

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docx_utils import (add_body, add_caption, add_picture, clone_table_after, delete_par,
                        fill_table, find_par, find_table, set_col_widths, set_text, style_run)

SRC = r"D:\Wechat\xwechat_files\wxid_dcxh5xewgm6222_0f6a\msg\file\2026-11\Web应用开发项目需求说明书模板.docx"
FIGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "figures")
OUT = r"E:\DeepWork\交付文档\Web应用开发项目需求说明书_云橙教务.docx"
os.makedirs(os.path.dirname(OUT), exist_ok=True)

doc = docx.Document(SRC)


def caption_after_el(el, text, size=10, space_before=6):
    """在指定 XML 元素之后插入一个居中的图/表题注段落。"""
    tmp = doc.add_paragraph()          # 先追加到文末
    el.addnext(tmp._p)                 # 再移动到目标位置
    r = tmp.add_run(text)
    style_run(r, size=size, bold=False, font_cn="宋体")
    tmp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tmp.paragraph_format.first_line_indent = Pt(0)
    tmp.paragraph_format.space_before = Pt(space_before)
    tmp.paragraph_format.space_after = Pt(8)
    return tmp


# ================================================================ 封面
set_text(find_par(doc, "项目名称："), "项目名称：基于 Spring Boot + Vue 的学生教务管理系统")
set_text(find_par(doc, "小组成员："), "小组成员：谭程（组长）、司宾凯、魏浩毅、邹攀、张三")

# ================================================================ 1 引言
p = find_par(doc, "说明本文档的编写目的")
set_text(p, "本文档是《Web 应用开发》课程项目《基于 Spring Boot + Vue 的学生教务管理系统》的需求说明书，"
            "面向指导教师、答辩评委与全体小组成员，用于明确系统要解决的问题、业务范围、功能边界与验收口径。"
            "文档中的角色定义、功能编号、数据表结构、接口清单与页面清单，既是后续概要设计与编码实现的输入，"
            "也是课程考核与验收测试的对照依据。凡实现与本文档不一致之处，须在附录 9.2 的需求变更记录中说明。")
delete_par(find_par(doc, "（填写说明：200 字左右"))

p = find_par(doc, "说明选题来源")
set_text(p, "本系统为自拟选题，面向高校院系教务与各二级学院教学秘书的日常学籍管理工作。目前多数院校的学籍异动"
            "（休学、复学、转专业、退学）仍以纸质申请单流转，审批进度无法实时追踪；学分与绩点分散在任课教师的 "
            "Excel 表格里，统计口径各不相同；毕业资格审核需要人工逐条比对培养方案，耗时且容易遗漏。")
add_body(p, "上述问题在小规模院系中尚可依靠人工经验弥补，一旦学生规模上升，就会出现「同一名学生在三张表里状态不一致」"
             "的情况。本系统把学籍档案、异动审批、成绩与学分、毕业资格与学业预警收进一条线上链路，"
             "以统一的学分口径和可追溯的状态流转替代手工台账，目标是让每一份学籍记录都能回答"
             "「现在是什么状态、为什么变成这个状态、下一步该做什么」。")

t = find_table(doc, "术语／缩略语")
fill_table(t, [
    ["术语／缩略语", "全称或含义", "说明"],
    ["JWT", "JSON Web Token", "用于登录态校验的令牌机制，前端每次请求携带"],
    ["RBAC", "基于角色的访问控制", "本系统按 5 类角色分配权限码，接口级校验"],
    ["BCrypt", "一种带盐的密码哈希算法", "密码只存摘要，不可逆"],
    ["SPA", "单页应用", "前端路由切换页面，不整页刷新"],
    ["RESTful", "表述性状态转移风格", "用 GET/POST/PUT/DELETE 表达资源操作"],
    ["学籍异动", "学生学籍状态的变化", "本系统含休学、复学、转专业、退学四类"],
    ["培养方案", "专业年级的课程与学分要求", "毕业资格审核的判定依据"],
    ["GPA", "平均学分绩点", "Σ(绩点×学分)/Σ学分"],
    ["乐观锁", "基于版本号的并发控制", "审批时比对 version，防止重复处理"],
    ["ORM", "对象关系映射", "本项目使用 Spring Data JPA"],
], size=9.5)

p = find_par(doc, "[1] 《Web应用开发课程考核方案》")
set_text(p, "[1] 《Web 应用开发课程考核方案》；[2] 《Web 应用开发项目分析设计报告》；"
            "[3] Spring Boot 3.2 Reference Documentation；[4] Spring Security 6 Reference；"
            "[5] MySQL 8.0 Reference Manual；[6] RFC 7519 JSON Web Token。")

# ================================================================ 2 项目概述
p = find_par(doc, "用 3～5 条可衡量的语句")
set_text(p, "（1）实现学生从入学建档到毕业资格审核的学籍全生命周期线上管理，支持 5 类角色、7 个核心业务模块；")
chain = add_body(p, "（2）四类学籍异动（休学、复学、转专业、退学）全部走「学生申请—教务审核—归档」线上审批，"
                    "状态与操作人全程可追溯，重复申请与并发审批均被系统拦截；")
chain = add_body(chain, "（3）依据培养方案自动计算每名学生的已修学分、必修/选修完成度与平均绩点，"
                        "支持按专业与年级批量生成毕业资格预审结果，并导出为 Excel 报表；")
chain = add_body(chain, "（4）对「学期挂科 ≥ 2 门」或「已修学分落后培养方案 ≥ 10 学分」的学生自动生成学业预警，"
                        "预警名单可查询、可标记处理；")
add_body(chain, "（5）管理驾驶舱提供学籍状态占比、专业分布、成绩分布、异动趋势 4 类以上图表，"
                "常规分页查询响应时间不超过 2 秒，支持不少于 5000 条成绩记录的分页检索。")

t = find_table(doc, "角色名称")
fill_table(t, [
    ["角色名称", "角色描述", "主要使用功能", "权限范围"],
    ["系统管理员", "负责账号与基础数据维护，不参与业务审批", "用户与角色管理、院系/专业/班级维护、操作日志查看", "全部数据的读写，但审批类操作需教务角色"],
    ["院系教务", "院系教务或二级学院教学秘书，本系统的核心使用者", "学籍建档与编辑、异动审核与归档、毕业资格预审、学业预警处理、报表导出", "全部业务数据的读写"],
    ["教师", "承担课程教学的任课教师", "查看本专业学籍、查询成绩与学分、查看学业预警", "只读，且仅限学籍与成绩相关页面"],
    ["学生", "在籍学生本人", "查看本人学籍档案、提交异动申请、查询学分进度与成绩", "仅本人数据；服务端按令牌身份反查，不接受前端传入的他人 id"],
], size=9.5)

t = find_table(doc, "类别")
fill_table(t, [
    ["类别", "选型内容", "版本要求"],
    ["开发语言", "Java（后端）、JavaScript / ES2020（前端）", "JDK 17+"],
    ["后端框架", "Spring Boot（含 Spring MVC）", "3.2.5"],
    ["持久层", "Spring Data JPA（Hibernate 6.4）", "随 Boot 3.2.5"],
    ["数据库", "MySQL", "8.0"],
    ["前端框架", "Vue 3 + Vite + Element Plus", "Vue 3.4 / Vite 5 / Element Plus 2.5"],
    ["状态与请求", "Pinia、Axios", "Pinia 2.x / Axios 1.x"],
    ["安全与鉴权", "Spring Security 6 + JWT（jjwt）", "jjwt 0.12.6"],
    ["其他", "Knife4j 在线接口文档、ECharts 图表、Apache POI（导出）", "Knife4j 4.5 / ECharts 5.5"],
], size=9.5)

p = find_par(doc, "说明开发周期")
set_text(p, "开发周期：第 13 周至第 15 周（2026 年 11 月 17 日至 12 月 9 日），其中需求与设计 5 天、"
            "编码 9 天、联调与文档回填 4 天。小组共 5 人，按「后端核心、前端与可视化、导出模块、登录与样式、"
            "数据库与文档」分工，实际投入开发的主要为 2 人，其余成员承担可独立交付的模块。")
add_body(p, "部署环境：单机部署，前端静态资源由 Spring Boot 内置 Tomcat 托管（端口 8317），MySQL 与应用同机；"
            "不涉及集群、容器编排与公网发布。数据规模假设：正式数据按 2000 名学生、300 门课程、5 万条成绩设计，"
            "演示数据为 120 名学生、1200 条成绩。并发假设：同时在线不超过 50 人，选课与审批高峰并发不超过 10，"
            "因此采用乐观锁而非分布式锁。")

# ================================================================ 3 功能需求
p = find_par(doc, "在此插入系统功能结构图")
set_text(p, "系统按「系统—模块—子功能」三级划分，共 6 个模块：权限与用户、学籍管理、异动审批、学分与成绩、"
            "毕业与预警、统计分析。模块之间的关系是：权限与用户为其余模块提供身份与授权基础；"
            "学籍管理维护学生主体数据，是异动、成绩、毕业审核的共同数据源；异动审批通过后回写学籍状态；"
            "学分与成绩为毕业审核与学业预警提供计算输入；统计分析对上述数据做聚合展示。")
delete_par(find_par(doc, "（填写说明：可用 ProcessOn"))
add_picture(p, os.path.join(FIGS, "fig-3-1-function.png"), 5.4, "图 3-1  系统功能结构图")

p = find_par(doc, "在此插入用例图")
set_text(p, "系统共 5 个参与者、12 个用例。登录为五个角色共有用例；其余用例按角色归属：系统管理员负责用户、"
            "角色与权限维护；院系教务负责学籍建档、异动审核、毕业预审、预警处理与报表导出；教师仅查询本专业学籍与成绩；"
            "学生只能查看本人档案、提交异动申请、查询学分进度。核心用例「提交异动申请—审核—归档」的详细规约见 3.4 节。")
add_picture(p, os.path.join(FIGS, "fig-3-2-usecase.png"), 5.6, "图 3-2  系统用例图")

p = find_par(doc, "按模块逐一填写下表")
set_text(p, "功能编号规则为「模块缩写-两位序号」：AUTH 权限与用户、STU 学籍、CHG 异动、SCR 学分与成绩、"
            "GRD 毕业与预警、RPT 统计、SYS 系统管理。优先级为「高」的功能为课程验收的必做项。")

t = find_table(doc, "所属模块", col=1)
fill_table(t, [
    ["编号", "所属模块", "功能名称", "功能描述与业务规则", "输入／输出", "优先级"],
    ["AUTH-01", "权限与用户", "登录鉴权", "校验账号密码（BCrypt 比对）；连续失败 5 次锁定 10 分钟；成功后签发 JWT，有效期 8 小时",
     "入：账号、密码；出：令牌、角色、权限码", "高"],
    ["AUTH-02", "权限与用户", "修改密码", "校验原密码，新密码不少于 6 位且两次输入一致", "入：原密码、新密码", "中"],
    ["AUTH-03", "权限与用户", "用户与角色维护", "分页查询账号，启停用、重置密码；角色为 ADMIN / AFFAIRS / TEACHER / STUDENT 四类",
     "入：账号信息、角色；出：分页列表", "高"],
    ["AUTH-04", "权限与用户", "权限码与菜单控制", "角色映射权限码（如 student:edit、change:audit）；前端据此控制菜单与按钮，后端 @PreAuthorize 兜底",
     "入：角色；出：权限码数组", "高"],
    ["STU-01", "学籍管理", "学籍建档与编辑", "新增/修改学籍；学号唯一；班级必须存在；删除受外键保护（有成绩或异动记录时禁止删除）",
     "入：学号、姓名、性别、班级、年级、状态；出：学籍行", "高"],
    ["STU-02", "学籍管理", "分页与条件查询", "关键字（学号/姓名）+ 班级 + 专业 + 学籍状态任意组合；每页 10 条，按学号排序",
     "入：page、size、条件；出：records、total", "高"],
    ["STU-03", "学籍管理", "学籍详情", "一次返回基本信息、异动历史（含审核意见）、学分进度与课程成绩单",
     "入：学生 id；出：详情聚合对象", "高"],
    ["STU-04", "学籍管理", "我的学籍", "学生按令牌身份反查本人档案，前端不传 id，无法越权查看他人", "入：令牌；出：本人详情", "高"],
    ["CHG-01", "异动审批", "提交异动申请", "四类异动；原因不少于 6 字；同一学生同时只允许一条在途单（草稿/待审），重复提交返回 409",
     "入：学生、类型、原因；出：草稿单据", "高"],
    ["CHG-02", "异动审批", "提交审批", "仅草稿可提交，提交后状态变为待审核，学生端只读", "入：单据 id；出：状态变更结果", "高"],
    ["CHG-03", "异动审批", "审核（通过/驳回）", "仅待审核可审；驳回必须填写意见；带 version 乐观锁，后到者返回 409；通过后回写学生学籍状态",
     "入：单据 id、结论、意见、版本号；出：审核结果", "高"],
    ["CHG-04", "异动审批", "归档", "仅已通过可归档，记录归档时间，之后不可再修改", "入：单据 id；出：归档结果", "中"],
    ["SCR-01", "学分与成绩", "成绩录入与发布", "按课程批量录入；百分制；及格线 60；发布后学生可见", "入：课程、成绩数组；出：成绩记录", "中"],
    ["SCR-02", "学分与成绩", "学分进度与 GPA", "单科绩点＝(总评−50)/10（<60 记 0）；GPA＝Σ(绩点×学分)/Σ学分；已修学分只计及格课程，重修取最高分",
     "入：学生 id；出：学分、GPA、课程明细", "高"],
    ["SCR-03", "学分与成绩", "课程成绩单", "按学期列出课程号、课程名、学分、成绩、绩点与是否通过", "入：学生 id；出：成绩列表", "中"],
    ["GRD-01", "毕业与预警", "批量毕业预审", "按专业+年级取培养方案，逐人比对：总学分、必修学分、选修学分、最低绩点四条规则，结果落库为快照",
     "入：专业、年级；出：通过/未通过人数与原因", "高"],
    ["GRD-02", "毕业与预警", "预审结果查询", "按结论（通过/未通过）筛选，展示未通过原因明细与审核时间", "入：page、size、结论；出：分页列表", "中"],
    ["GRD-03", "毕业与预警", "学业预警生成", "规则一：同一次考试挂科 ≥ 2 门；规则二：已修学分落后方案 ≥ 10 学分；按学期先删后插，保证幂等",
     "入：学期；出：新增预警条数", "高"],
    ["GRD-04", "毕业与预警", "预警处理", "未处理预警可标记为已处理，保留处理时间", "入：预警 id；出：处理结果", "中"],
    ["RPT-01", "统计分析", "驾驶舱图表", "4 个 KPI（在籍人数、待审异动、未处理预警、毕业通过率）＋ 4 组图表，数据由后端聚合",
     "入：无；出：聚合数据", "高"],
    ["RPT-02", "统计分析", "报表导出（Excel）", "按当前筛选条件导出学籍名册与毕业审核结果，生成 .xlsx，表头带列名与导出时间",
     "入：查询条件；出：Excel 文件流", "中"],
    ["SYS-01", "系统管理", "基础数据维护", "院系、专业、班级、学期的增删改查，供下拉框使用", "入：基础数据；出：列表", "中"],
    ["SYS-02", "系统管理", "操作日志", "记录登录、审批、批量预审等关键动作（操作人、动作、IP、时间）", "入：动作信息；出：日志列表", "低"],
], size=8)
set_col_widths(t, [0.62, 0.72, 0.95, 1.96, 1.02, 0.5])

p = find_par(doc, "选取 1～2 个核心业务流程")
set_text(p, "核心业务流程选取「学籍异动审批」，它同时覆盖正常流程、驳回分支与并发冲突三种情况。状态机共 5 个状态："
            "DRAFT（草稿）、PENDING（待审核）、APPROVED（已通过）、REJECTED（已驳回）、ARCHIVED（已归档）。")
chain = p
for s in [
    "① 申请：学生（或教务代为录入）选择异动类型、填写原因，系统生成草稿单，状态 DRAFT。同一学生若已有草稿或待审单据，"
    "新申请被拒绝并返回 409，避免同一事件重复报单。",
    "② 提交：确认材料后提交，状态 DRAFT → PENDING，申请时间刷新，学生端转为只读。",
    "③ 审核：院系教务在待办列表中打开单据，选择「通过」或「驳回」。驳回时必须填写审核意见，否则接口返回 400 并提示原因；"
    "通过时系统在同一事务内把学生表的学籍状态回写为对应值（休学→休学、复学→在读、转专业→转专业、退学→退学）。",
    "④ 并发冲突：审核请求携带页面加载时的 version。若两名教务同时处理同一单据，后提交者的 version 与库中不一致，"
    "接口返回 409「该申请已被其他院系教务理」，前端提示刷新，从而避免同一单据被审两次。",
    "⑤ 归档：审核通过的单据由教务归档，状态 APPROVED → ARCHIVED，写入归档时间，之后不可再修改，仅可查询。",
    "⑥ 驳回重提：被驳回的单据保留历史记录，学生补充材料后重新发起，系统生成新单据，旧单据作为过程痕迹保留。",
]:
    chain = add_body(chain, s, size=11)

# ================================================================ 4 数据需求
p = find_par(doc, "在此插入 ER 图")
set_text(p, "系统共 13 张表，其中 11 个核心实体。实体之间的联系以 1:n 为主：院系—专业—班级—学生构成组织结构链，"
            "学生与成绩、异动、预警、毕业审核均为一对多。两处多对多联系通过中间表拆解：培养方案与课程的多对多拆为 "
            "plan_course（记录课程在方案中的性质与建议学期）；学生与课程的多对多由 score 承载，"
            "以（学生, 课程, 学期）唯一索引约束。")
add_picture(p, os.path.join(FIGS, "fig-4-1-er.png"), 5.6, "图 4-1  系统 ER 图")

t = find_table(doc, "中文含义", col=2)
fill_table(t, [
    ["序号", "表名", "中文含义", "主要字段", "说明"],
    ["1", "sys_user", "用户表", "id、username、password、role_code、status", "密码 BCrypt 存储"],
    ["2", "department", "院系表", "id、dept_code、dept_name", "组织结构顶层"],
    ["3", "major", "专业表", "id、major_code、major_name、dept_id", "外键指向院系"],
    ["4", "class_info", "班级表", "id、class_name、major_id、grade、counselor", "外键指向专业"],
    ["5", "student", "学生表", "id、user_id、student_no、name、class_id、status", "学籍状态随审批回写"],
    ["6", "course", "课程表", "id、course_no、course_name、credit、course_type", "课程库"],
    ["7", "training_plan", "培养方案表", "id、major_id、grade、total_credit、required_credit、min_gpa", "毕业审核依据"],
    ["8", "plan_course", "方案课程表", "id、plan_id、course_id、course_type、semester_no", "多对多拆解表"],
    ["9", "score", "成绩表", "id、student_id、course_id、semester、total_score、grade_point", "唯一索引（学生,课程,学期）"],
    ["10", "student_status_change", "学籍异动表", "id、student_id、change_type、status、version", "状态机 + 乐观锁"],
    ["11", "graduation_audit", "毕业审核表", "id、student_id、plan_id、result、fail_reason、gpa", "预审结果快照"],
    ["12", "warning_record", "学业预警表", "id、student_id、semester、warning_type、status", "两类预警规则"],
    ["13", "operation_log", "操作日志表", "id、username、action、detail、ip", "关键动作留痕"],
], size=8.5)
set_col_widths(t, [0.4, 1.55, 0.9, 2.1, 1.0])

# ---------- 4.3 数据字典：1 张模板表 + 4 张克隆表 ----------
p = find_par(doc, "每张核心表一张数据字典")
set_text(p, "以下给出 5 张核心表的数据字典，其余表结构以 sql/01_schema.sql 中的字段注释为准。")

DICTS = [
    ("表 4-3-1  sys_user 用户表数据字典", [
        ["字段名", "数据类型", "长度", "是否为空", "约束", "说明"],
        ["id", "BIGINT", "", "否", "主键、自增", "用户 ID"],
        ["username", "VARCHAR", "50", "否", "唯一索引", "登录账号"],
        ["password", "VARCHAR", "100", "否", "", "BCrypt 摘要"],
        ["real_name", "VARCHAR", "50", "否", "", "真实姓名"],
        ["role_code", "VARCHAR", "20", "否", "", "ADMIN/AFFAIRS/TEACHER/STUDENT"],
        ["status", "TINYINT", "", "否", "默认 1", "1 启用，0 禁用"],
        ["fail_count", "INT", "", "否", "默认 0", "连续登录失败次数"],
        ["lock_until", "DATETIME", "", "是", "", "锁定截止时间"],
        ["created_at", "DATETIME", "", "否", "默认当前时间", "创建时间"],
    ]),
    ("表 4-3-2  student 学生表数据字典", [
        ["字段名", "数据类型", "长度", "是否为空", "约束", "说明"],
        ["id", "BIGINT", "", "否", "主键、自增", "学生 ID"],
        ["user_id", "BIGINT", "", "是", "外键 → sys_user.id", "绑定的登录账号"],
        ["student_no", "VARCHAR", "20", "否", "唯一索引", "学号"],
        ["name", "VARCHAR", "50", "否", "", "姓名"],
        ["gender", "VARCHAR", "4", "否", "", "男 / 女"],
        ["class_id", "BIGINT", "", "否", "外键 → class_info.id", "所属班级"],
        ["enroll_year", "INT", "", "否", "", "入学年份（年级）"],
        ["status", "VARCHAR", "20", "否", "默认「在读」", "在读/休学/转专业/退学/毕业"],
        ["phone", "VARCHAR", "20", "是", "", "联系电话"],
        ["email", "VARCHAR", "64", "是", "", "邮箱"],
    ]),
    ("表 4-3-3  student_status_change 学籍异动表数据字典", [
        ["字段名", "数据类型", "长度", "是否为空", "约束", "说明"],
        ["id", "BIGINT", "", "否", "主键、自增", "单据 ID"],
        ["student_id", "BIGINT", "", "否", "外键 → student.id", "申请学生"],
        ["change_type", "VARCHAR", "20", "否", "", "休学/复学/转专业/退学"],
        ["reason", "VARCHAR", "255", "否", "", "申请原因（≥6 字）"],
        ["status", "VARCHAR", "20", "否", "默认 DRAFT", "DRAFT/PENDING/APPROVED/REJECTED/ARCHIVED"],
        ["apply_time", "DATETIME", "", "否", "", "申请时间"],
        ["audit_by", "VARCHAR", "50", "是", "", "审核人"],
        ["audit_opinion", "VARCHAR", "255", "是", "", "审核意见（驳回必填）"],
        ["audit_time", "DATETIME", "", "是", "", "审核时间"],
        ["archive_time", "DATETIME", "", "是", "", "归档时间"],
        ["version", "INT", "", "否", "默认 0", "乐观锁版本号"],
    ]),
    ("表 4-3-4  score 成绩表数据字典", [
        ["字段名", "数据类型", "长度", "是否为空", "约束", "说明"],
        ["id", "BIGINT", "", "否", "主键、自增", "成绩 ID"],
        ["student_id", "BIGINT", "", "否", "外键 → student.id", "学生"],
        ["course_id", "BIGINT", "", "否", "外键 → course.id", "课程"],
        ["semester", "VARCHAR", "20", "否", "唯一索引组合", "学期，如 2024-2025-1"],
        ["total_score", "DECIMAL", "5,1", "否", "0～100", "总评成绩"],
        ["grade_point", "DECIMAL", "3,2", "否", "", "绩点"],
        ["is_pass", "TINYINT", "", "否", "", "1 及格，0 不及格"],
        ["exam_type", "VARCHAR", "10", "否", "默认「正考」", "正考/补考/重修"],
    ]),
    ("表 4-3-5  graduation_audit 毕业审核结果表数据字典", [
        ["字段名", "数据类型", "长度", "是否为空", "约束", "说明"],
        ["id", "BIGINT", "", "否", "主键、自增", "记录 ID"],
        ["student_id", "BIGINT", "", "否", "外键 → student.id", "学生"],
        ["plan_id", "BIGINT", "", "否", "外键 → training_plan.id", "依据的培养方案"],
        ["result", "VARCHAR", "10", "否", "", "PASS / FAIL"],
        ["fail_reason", "VARCHAR", "255", "是", "", "未通过原因明细"],
        ["total_credit", "DECIMAL", "5,1", "是", "", "已修学分快照"],
        ["gpa", "DECIMAL", "3,2", "是", "", "平均绩点快照"],
        ["audit_time", "DATETIME", "", "否", "默认当前时间", "审核时间"],
    ]),
]

first_tbl = find_table(doc, "字段名")
WIDTHS = [1.05, 0.85, 0.55, 0.6, 1.35, 1.4]

cap_text, cap_rows = DICTS[0]
fill_table(first_tbl, cap_rows, size=8.5)
set_col_widths(first_tbl, WIDTHS)
cap0 = caption_after_el(p._p, cap_text)
first_tbl._tbl.addprevious(cap0._p)   # 题注移到表格上方

prev_el = first_tbl._tbl
for caption, rows in DICTS[1:]:
    cap = caption_after_el(prev_el, caption)
    new_tbl = clone_table_after(cap._p, first_tbl, first_tbl._parent)
    fill_table(new_tbl, rows, size=8.5)
    set_col_widths(new_tbl, WIDTHS)
    prev_el = new_tbl._tbl

# ================================================================ 5 接口需求
p = find_par(doc, "列出前后端交互的主要 RESTful 接口")
set_text(p, "系统提供 22 个 RESTful 接口，统一以 /api 开头，请求与响应均为 JSON。鉴权采用 JWT：登录成功后返回令牌，"
            "后续请求在请求头携带 Authorization: Bearer <token>，服务端验签后把「用户名 + 角色」写入安全上下文，"
            "再由方法级注解判断权限。")
add_body(p, "统一响应体：{\"code\": 200, \"message\": \"ok\", \"data\": { }}；分页数据为 "
             "{\"records\": [], \"total\": 0, \"current\": 1, \"size\": 10}。错误码约定：400 参数或业务校验失败、"
             "401 未登录或令牌失效、403 越权、409 业务冲突（重复申请、版本冲突）、423 账号锁定。", size=11)

t = find_table(doc, "接口名称", col=1)
fill_table(t, [
    ["编号", "接口名称", "请求方式", "接口路径", "主要参数", "是否鉴权"],
    ["API-01", "用户登录", "POST", "/api/auth/login", "username、password", "否"],
    ["API-02", "当前用户信息", "GET", "/api/auth/me", "—", "是"],
    ["API-03", "学籍分页查询", "GET", "/api/students/page", "page、size、keyword、classId、majorId、status", "是"],
    ["API-04", "学籍详情", "GET", "/api/students/{id}", "id", "是"],
    ["API-05", "我的学籍", "GET", "/api/students/me", "—（按令牌身份）", "是"],
    ["API-06", "新增学籍", "POST", "/api/students", "studentNo、name、gender、classId 等", "是"],
    ["API-07", "修改学籍", "PUT", "/api/students/{id}", "id、业务字段", "是"],
    ["API-08", "删除学籍", "DELETE", "/api/students/{id}", "id", "是"],
    ["API-09", "异动分页查询", "GET", "/api/status-changes/page", "page、size、status、changeType、keyword", "是"],
    ["API-10", "异动详情", "GET", "/api/status-changes/{id}", "id", "是"],
    ["API-11", "创建异动申请", "POST", "/api/status-changes", "studentId、changeType、reason", "是"],
    ["API-12", "提交审批", "POST", "/api/status-changes/{id}/submit", "id", "是"],
    ["API-13", "审核异动", "POST", "/api/status-changes/{id}/audit", "result、opinion、version", "是"],
    ["API-14", "归档", "POST", "/api/status-changes/{id}/archive", "id", "是"],
    ["API-15", "学分进度", "GET", "/api/credits/{studentId}", "studentId", "是"],
    ["API-16", "批量毕业预审", "POST", "/api/graduation/audit/batch", "majorId、grade", "是"],
    ["API-17", "预审结果分页", "GET", "/api/graduation/page", "page、size、result、keyword", "是"],
    ["API-18", "预警分页查询", "GET", "/api/warnings/page", "page、size、status、type", "是"],
    ["API-19", "生成学业预警", "POST", "/api/warnings/generate", "semester", "是"],
    ["API-20", "驾驶舱汇总", "GET", "/api/dashboard/summary", "—", "是"],
    ["API-21", "基础数据字典", "GET", "/api/meta", "—", "是"],
    ["API-22", "导出学籍名册", "GET", "/api/export/students", "查询条件", "是"],
], size=8)
set_col_widths(t, [0.58, 1.0, 0.62, 1.7, 1.32, 0.5])

# ================================================================ 6 界面需求
p = find_par(doc, "列出页面清单并附主要页面原型图")
set_text(p, "前端共 9 个页面，采用「登录页 + 主框架 + 内容区」的结构：登录成功后进入主框架，左侧为固定导航，"
            "右侧按路由切换内容区，未登录访问任何页面都会被重定向到登录页。页面采用浅蓝底色、白色圆角卡片、"
            "蔚蓝主色与橙红强调色的视觉方案，表单与表格在 1280～1920 宽度下自适应。")

t = find_table(doc, "对应路由", col=2)
fill_table(t, [
    ["编号", "页面名称", "对应路由", "主要元素与交互", "备注"],
    ["UI-01", "登录页", "/login", "账号、密码、登录按钮、错误提示、演示角色快捷入口", "无需鉴权"],
    ["UI-02", "驾驶舱", "/dashboard", "4 个 KPI 卡片、4 组图表、本期要点", "首页"],
    ["UI-03", "学籍档案", "/students", "关键字/班级/状态筛选、表格、分页、详情与编辑入口", "分页 + 条件查询"],
    ["UI-04", "学籍详情", "弹窗", "基本信息、学分进度环、课程成绩、异动时间线", "三合一详情"],
    ["UI-05", "异动审批", "/changes", "状态筛选、单据列表、新建申请、审核弹窗", "状态机操作"],
    ["UI-06", "毕业审核", "/graduation", "专业/年级选择、批量预审、结果列表与原因", "四条规则"],
    ["UI-07", "学业预警", "/warnings", "学期选择、重新生成、预警列表、标记处理", "两类预警"],
    ["UI-08", "我的学籍", "/me", "本人档案、学分进度、异动记录", "学生角色"],
    ["UI-09", "关于/代码导览", "/about", "技术栈、接口清单、模块分工", "答辩辅助"],
], size=8.5)
set_col_widths(t, [0.55, 1.0, 0.95, 2.2, 1.05])
add_picture(p, os.path.join(FIGS, "fig-6-1-wireframe.png"), 5.6, "图 6-1  主要页面线框图")

# ================================================================ 7 非功能需求
for tb in doc.tables:
    if len(tb.columns) == 3 and tb.rows[0].cells[2].text.strip() == "验收方式":
        fill_table(tb, [
            ["类别", "需求描述", "验收方式"],
            ["性能", "常规查询响应时间不超过 2 秒；学籍与成绩列表支持不少于 5000 条记录的分页查询，单页 10 条", "现场实测（浏览器 Network 面板）"],
            ["安全", "密码 BCrypt 加密存储；接口 JWT 鉴权；参数校验；方法级权限控制防越权；JPA 参数绑定防 SQL 注入", "代码审查与越权测试"],
            ["可用性", "操作有明确反馈（提示条/弹窗）；表单校验完整；异常统一返回中文提示，不暴露堆栈", "演示检查"],
            ["兼容性", "支持 Chrome、Edge 最新版本；1366×768 及以上分辨率无错位", "双浏览器验证"],
            ["可维护性", "Controller / Service / Repository 分层清晰；数据库连接与密钥外置到配置文件；接口说明完整", "代码审查"],
            ["数据完整性", "表间外键约束；删除被引用的学生返回 409；审批通过回写学籍状态在同一事务内完成", "异常场景测试"],
        ], size=9)
        break

# ================================================================ 8 验收标准
p = find_par(doc, "（1）高优先级功能全部实现")
set_text(p, "（1）3.3 节中优先级为「高」的功能全部实现并可现场演示，需求覆盖率不低于 90%；")
p2 = find_par(doc, "（2）登录与 JWT 鉴权")
set_text(p2, "（2）登录与 JWT 鉴权、学籍增删改查、分页与条件查询、异动审批流转可完整演示且无报错；")
p3 = find_par(doc, "（3）数据库脚本可一键重建")
set_text(p3, "（3）sql/01_schema.sql 可在空库一键重建，sql/02_seed.sql 可恢复演示数据；接口说明完整，可对照调试；")
p4 = find_par(doc, "（4）本说明书与最终实现保持一致")
set_text(p4, "（4）本说明书与最终实现保持一致，角色、字段、接口路径无出入，如有变更须在 9.2 节记录；")
chain = add_body(p4, "（5）越权场景可复现：学生账号访问学籍列表接口返回 403，教师账号执行审批返回 403；")
add_body(chain, "（6）异常场景可复现：驳回不填意见返回 400，重复提交异动返回 409，并发审批后到者返回 409。")

# ================================================================ 9 附录
t = find_table(doc, "承担角色", col=2)
fill_table(t, [
    ["姓名", "学号", "承担角色", "负责模块", "本人确认签字"],
    ["谭程", "", "组长 / 后端核心（难点）", "数据库设计、JWT + RBAC 鉴权、异动审批状态机与乐观锁、毕业审核规则", ""],
    ["司宾凯", "", "导出模块", "报表导出（Excel）：按筛选条件导出学籍名册与毕业审核结果", ""],
    ["魏浩毅", "", "登录页与视觉", "登录页结构、配色变量、卡片与标签组件、响应式适配", ""],
    ["邹攀", "", "学籍列表页", "分页与条件查询、新增/编辑表单、列表渲染与交互", ""],
    ["张三", "", "数据库与文档", "建表脚本、种子数据、数据字典、ER 图与需求文档整理", ""],
], size=9)

t = find_table(doc, "变更内容", col=2)
fill_table(t, [
    ["编号", "变更日期", "变更内容", "变更原因", "提出人", "是否影响进度"],
    ["V1.1", "2026-11-27", "新增 RPT-02「报表导出（Excel）」功能，负责人司宾凯", "组内分工调整，需为组员分配可独立交付的模块", "谭程", "否"],
    ["V1.2", "2026-11-28", "明确前端由原生页面迁移至 Vue 3 + Element Plus，接口契约不变", "满足课程技术栈要求，降低后续维护成本", "谭程", "是（+2 天）"],
], size=8.5)

doc.save(OUT)
print("saved:", OUT)
