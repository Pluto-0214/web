# -*- coding: utf-8 -*-
"""把 v2 的扩展（5 角色、教师体系、成绩录入、通知中心、三级审批）同步进两份说明书。"""
import copy
import io

import docx
from docx.shared import Pt

REQ = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统需求说明书.docx"
DES = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统分析设计说明书.docx"
LOG = []


def set_cell(cell, text, size=8.5):
    p = cell.paragraphs[0]
    if p.runs:
        p.runs[0].text = str(text)
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
    else:
        p.add_run(str(text))
    for r in cell.paragraphs[0].runs:
        r.font.size = Pt(size)


def append_row(tbl, values, size=8.5):
    new_tr = copy.deepcopy(tbl.rows[-1]._tr)
    tbl._tbl.append(new_tr)
    row = tbl.rows[-1]
    for i, v in enumerate(values):
        if i < len(row.cells):
            set_cell(row.cells[i], v, size)


def rebuild(tbl, rows, size=8.5):
    """保留表头，清掉其余行后按 rows 重建"""
    while len(tbl.rows) > 1:
        tbl._tbl.remove(tbl.rows[-1]._tr)
    for r in rows:
        append_row(tbl, r, size)


# ==================== 需求说明书 ====================
d = docx.Document(REQ)

# 1) 角色表：4 类 → 5 类
roles = [
    ["系统管理员", "平台维护者，拥有全部权限", "用户管理、教师管理、院系/专业/班级维护、操作日志", "全部数据读写，可配置任意角色"],
    ["院系教务", "院系教务工作人员，系统核心使用者", "学籍维护、异动终审、毕业资格预审、学业预警、成绩查询、教师管理、报表导出", "全部业务数据读写"],
    ["任课老师", "按课程自动生成的授课教师", "录入与修改本人所教课程的成绩", "仅本人课程成绩，不能查看学生档案与联系方式"],
    ["辅导员", "按班级自动生成的带班教师", "审核本班学生异动申请、查看本班学生档案与成绩、处理本班预警", "仅本班学生的数据"],
    ["学生", "在读学生本人", "查看本人学籍、提交异动申请、接收申请结果与预警通知", "仅本人数据，越权访问一律 403"],
]
rebuild(d.tables[2], roles, size=8.5)
LOG.append("需求·角色表 -> 5 类")

# 2) 功能明细：改 3 条 + 补 4 条
feat = d.tables[4]
for row in feat.rows:
    code = row.cells[0].text.strip()
    if code == "AUTH-02":
        rebuild_src = ["AUTH-02", "权限与用户", "首次登录注册（改密）", "学生与教师用初始密码首次登录后强制设置新密码，完成后才可进入系统",
                       "入：原密码、新密码；出：注册完成", "高"]
        for i, v in enumerate(rebuild_src):
            set_cell(row.cells[i], v)
    elif code == "SCR-01":
        vals = ["SCR-01", "学籍与成绩", "成绩录入", "任课老师按课程录入与修改成绩，系统按统一口径重算绩点与是否通过",
                "入：课程、成绩；出：成绩记录", "高"]
        for i, v in enumerate(vals):
            set_cell(row.cells[i], v)
    elif code == "CHG-03":
        vals = ["CHG-03", "异动审批", "院系教务终审", "院系教务对辅导员已通过的申请做终审；驳回必填意见；version 防并发",
                "入：申请 id、结论、版本号；出：终审结果", "高"]
        for i, v in enumerate(vals):
            set_cell(row.cells[i], v)

append_row(feat, ["AUTH-05", "权限与用户", "教师管理", "教务/管理员查看教师列表，新增教师（工号自 142800001 顺延）、启停用、重置密码",
                  "入：教师信息；出：新工号与登录账号", "高"])
append_row(feat, ["CHG-05", "异动审批", "辅导员审核", "辅导员审核本班学生的异动申请，通过后转院系教务终审，驳回必填意见",
                  "入：申请 id、结论、意见；出：流转结果", "高"])
append_row(feat, ["NOTICE-01", "消息通知", "学生通知中心", "学生接收异动审批结果与学业预警通知，可标记已读",
                  "入：分页参数；出：通知列表与未读数", "中"])
append_row(feat, ["NOTICE-02", "消息通知", "教师通知中心", "辅导员接收学生提交的申请与院系教务预警；任课老师接收系统通知",
                  "入：分页参数；出：通知列表与未读数", "中"])
LOG.append("需求·功能明细 -> 27 条")

# 3) 数据表清单 +4
for t in d.tables:
    if t.rows[0].cells[0].text.strip() == "序号" and "表名" in t.rows[0].cells[1].text:
        append_row(t, ["14", "teacher", "教师表", "工号、姓名、类型（任课/辅导员）、职称、院系、状态", "k12 新增"])
        append_row(t, ["15", "course_teacher", "课程任课教师", "课程 id、教师 id", "一门课一名任课老师"])
        append_row(t, ["16", "class_advisor", "班级辅导员", "班级 id、教师 id", "一个班一名辅导员"])
        append_row(t, ["17", "notification", "站内通知", "接收人、类型、标题、内容、已读标记", "异动与预警推送"])
        LOG.append("需求·数据表 -> 17 张")
        break

# 4) 接口清单 +13
apis = [
    ["API-29", "首次登录改密", "POST", "/api/auth/change-password", "oldPassword、newPassword", "是"],
    ["API-30", "教师分页", "GET", "/api/teachers/page", "page、size、keyword、type", "是"],
    ["API-31", "新增教师", "POST", "/api/teachers", "name、type、title、deptId、phone", "是"],
    ["API-32", "教师启停用", "PUT", "/api/teachers/{id}/status", "id", "是"],
    ["API-33", "重置教师密码", "POST", "/api/teachers/{id}/reset-password", "id", "是"],
    ["API-34", "任课老师课程列表", "GET", "/api/scores/courses", "无", "是"],
    ["API-35", "录分表", "GET", "/api/scores/entry", "courseId", "是"],
    ["API-36", "保存成绩", "POST", "/api/scores/{scoreId}", "scoreId、totalScore", "是"],
    ["API-37", "成绩查询", "GET", "/api/scores/page", "page、size、keyword、classId、courseId", "是"],
    ["API-38", "我的通知", "GET", "/api/notifications/my", "page、size、unreadOnly", "是"],
    ["API-39", "标记通知已读", "POST", "/api/notifications/{id}/read", "id", "是"],
    ["API-40", "全部标记已读", "POST", "/api/notifications/read-all", "无", "是"],
    ["API-41", "辅导员审核", "POST", "/api/status-changes/{id}/teacher-audit", "result、opinion、version", "是"],
]
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["编号", "接口名称"]:
        for row in apis:
            append_row(t, row)
        LOG.append("需求·接口清单 -> 41 个")
        break

# 5) 页面清单 +6
pages = [
    ["UI-10", "完成注册（改密）", "/change-password", "原密码、新密码、确认密码；改完自动跳首页", "学生与教师首登必过"],
    ["UI-11", "我的异动申请", "/mine-changes", "申请类型、原因、草稿与提交、进度查看", "学生专用"],
    ["UI-12", "成绩录入", "/scores", "课程下拉、学号与分数表格、行内保存", "任课老师专用"],
    ["UI-13", "成绩查询", "/score-board", "按学号/班级筛选，显示姓名与成绩", "辅导员只看本班"],
    ["UI-14", "教师管理", "/teachers", "教师列表、类型筛选、新增、启停用、重置密码", "教务与管理员"],
    ["UI-15", "通知中心", "/notices", "通知列表、未读角标、标记已读、跳转关联单据", "全角色"],
]
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if "页面名称" in hdr:
        for row in pages:
            append_row(t, row)
        LOG.append("需求·页面清单 -> 15 个")
        break

# 6) 页面数量文字
for p in d.paragraphs:
    if "前端共" in p.text and "个页面" in p.text:
        p.runs[0].text = p.text.replace("9 个页面", "15 个页面").replace("8 个页面", "15 个页面")
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
        break

# 7) 验收标准 +2
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["编号", "验收标准"]:
        append_row(t, ["7", "五类角色登录后菜单与数据范围正确：学生仅见本人数据，辅导员仅见本班，任课老师只能录本人课程成绩", "演示 + 截图"])
        append_row(t, ["8", "学生与教师首次登录强制改密后才可进入系统；异动申请走完辅导员→院系教务两级审批并收到通知", "演示 + 截图"])
        LOG.append("需求·验收标准 -> 8 条")
        break

d.save(REQ)

# ==================== 设计说明书 ====================
d = docx.Document(DES)

# 1) 模块表 +2
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["模块编号", "模块名称"]:
        append_row(t, ["M08", "成绩录入", "任课老师按课程录分、绩点重算、辅导员与教务查询", "司宾凯"])
        append_row(t, ["M09", "消息通知", "异动流转与学业预警的站内通知、未读与已读", "谭程"])
        LOG.append("设计·模块表 -> 9 个")
        break

# 2) 数据表清单 +4
for t in d.tables:
    if t.rows[0].cells[0].text.strip() == "序号" and "表名" in str(t.rows[0].cells[1].text):
        append_row(t, ["14", "teacher", "教师表", "工号、姓名、类型、职称、院系、状态", "k12 新增"])
        append_row(t, ["15", "course_teacher", "课程任课教师", "课程 id、教师 id", "一门课一名任课老师"])
        append_row(t, ["16", "class_advisor", "班级辅导员", "班级 id、教师 id", "一个班一名辅导员"])
        append_row(t, ["17", "notification", "站内通知", "接收人、类型、标题、已读标记", "异动与预警推送"])
        break

# 3) 接口表 +13（与需求一致）
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["编号", "接口名称"] and "路径" in hdr:
        for row in apis:
            append_row(t, row)
        LOG.append("设计·接口表 -> 41 个")
        break

# 4) 页面表 +6
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if "页面名称" in hdr:
        for row in pages:
            append_row(t, [row[0], row[1], row[2], row[3], row[4]])
        LOG.append("设计·页面表 -> 15 个")
        break

# 5) 用例表 +3
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["用例编号", "用例名称"]:
        append_row(t, ["UC-07", "首次登录改密", "学生 / 任课老师 / 辅导员", "账号处于首登状态",
                       "初始密码登录 → 系统跳转改密页 → 设置新密码 → 进入首页", "注册完成，可正常使用"])
        append_row(t, ["UC-08", "成绩录入", "任课老师", "已完成注册并绑定课程",
                       "选择课程 → 载入学号清单 → 修改分数 → 保存 → 系统重算绩点", "成绩与绩点更新"])
        append_row(t, ["UC-09", "异动三级审批", "学生 / 辅导员 / 教务", "学生有在途申请",
                       "学生提交 → 辅导员审核 → 院系教务终审 → 归档；每步推送通知", "学籍状态按结论回写"])
        LOG.append("设计·用例表 -> 9 条")
        break

d.save(DES)
LOG.append("设计·数表与接口已补")

io.open(r"D:\JavaClass\Final_Project\tools\_doc_sync_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("done")
