# -*- coding: utf-8 -*-
"""第 1–5 批完成后的文档同步。"""
import copy
import io

import docx
from docx.shared import Pt

REQ = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统需求说明书.docx"
DES = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统分析设计说明书.docx"
ABOUT = r"D:\JavaClass\Final_Project\交付文档\关于代码导览.docx"
LOG = []

FEATURES = [
    ["SYS-01", "系统维护", "操作日志", "登录与所有增删改、审批、导出操作留痕；按账号、动作、日期查询", "入：筛选条件；出：日志列表", "高"],
    ["SYS-02", "系统维护", "批量导入", "学生、教师、成绩、用户账号 Excel 模板导入；逐行校验并返回失败原因", "入：xlsx；出：成功/失败统计", "中"],
    ["SCR-04", "成绩与学分", "成绩发布与多轮成绩", "成绩可按课程+学期发布/取消发布；支持正考/补考/重修/缓考多轮，学分取最高", "入：课程、学期；出：发布条数", "高"],
    ["SCR-05", "毕业与预警", "毕业预审申诉", "学生对未通过预审结果提交申诉，教务受理或驳回并回复", "入：申诉理由；出：申诉记录", "中"],
    ["RPT-03", "系统维护", "预警规则配置", "挂科门数、学分落后阈值可配置，重新生成预警按新阈值计算", "入：阈值；出：配置结果", "中"],
    ["AUTH-06", "权限与用户", "角色权限配置", "角色、权限、角色权限三表；管理员勾选保存即时生效", "入：角色权限码；出：保存结果", "中"],
    ["AUTH-07", "权限与用户", "院系数据隔离", "账号可归属院系，非管理员只看本院学生、异动、预警、成绩、教师与预审", "入：院系；出：按范围过滤的数据", "中"],
    ["CHG-06", "异动审批", "审批流配置", "异动审批环节可配置名称、参与角色与启用状态；停用辅导员环节直接终审", "入：环节配置；出：生效流程", "中"],
    ["CHG-07", "异动审批", "异动附件", "申请可上传证明材料（pdf/jpg/png/doc/docx，≤5MB），按角色可查可下", "入：文件；出：附件记录", "中"],
    ["STU-06", "学籍管理", "档案扩展与脱敏", "身份证、住址、监护人、照片字段；辅导员查看脱敏，管理员/教务/本人看明文", "入：档案字段；出：脱敏后的档案", "中"],
    ["STU-07", "学籍管理", "毕业退学归档", "毕业需通过预审、退学需状态为退学；归档后学籍只读并记录归档经办人", "入：类型、说明；出：归档记录", "中"],
]

TABLES = [
    ["14", "score_change_log", "成绩修改留痕", "成绩 id、学号、课程、旧值、新值、动作、操作人", "第 1 批"],
    ["15", "system_config", "系统配置", "配置键、配置值、说明", "预警阈值等"],
    ["16", "graduation_appeal", "毕业预审申诉", "预审记录、学生、理由、状态、回复、处理人", "第 3 批"],
    ["17", "sys_role", "角色表", "角色编码、名称、说明", "RBAC 三表"],
    ["18", "sys_permission", "权限表", "权限码、名称、模块", "RBAC 三表"],
    ["19", "sys_role_permission", "角色权限表", "角色编码、权限码", "RBAC 三表"],
    ["20", "approval_stage", "审批环节配置", "环节编码、顺序、名称、参与角色、启用", "审批流配置"],
    ["21", "change_attachment", "异动附件", "申请 id、文件名、存储名、类型、大小、上传人", "第 5 批"],
    ["22", "student_archive", "学生归档记录", "学生、归档类型、原因、经办人、时间", "第 5 批"],
]

APIS = [
    ["操作日志分页", "GET", "/api/logs/page", "page、size、username、action、from、to", "是"],
    ["批量导入学生", "POST", "/api/import/students", "MultipartFile file", "是"],
    ["批量导入教师", "POST", "/api/import/teachers", "MultipartFile file", "是"],
    ["批量导入成绩", "POST", "/api/import/scores", "MultipartFile file", "是"],
    ["批量导入用户", "POST", "/api/import/users", "MultipartFile file", "是"],
    ["下载导入模板", "GET", "/api/import/template/{type}", "type：students/teachers/scores/users", "是"],
    ["新增成绩行", "POST", "/api/scores", "courseId、studentNo、semester、totalScore、examType", "是"],
    ["删除成绩行", "DELETE", "/api/scores/{scoreId}", "scoreId", "是"],
    ["成绩修改记录", "GET", "/api/scores/{scoreId}/logs", "scoreId", "是"],
    ["发布/取消发布成绩", "POST", "/api/scores/publish", "courseId、semester、published", "是"],
    ["撤回异动申请", "POST", "/api/status-changes/{id}/withdraw", "id", "是"],
    ["删除异动草稿", "DELETE", "/api/status-changes/{id}", "id", "是"],
    ["我的毕业预审结果", "GET", "/api/graduation/my", "无", "是"],
    ["提交毕业预审申诉", "POST", "/api/graduation/appeals", "auditId、reason", "是"],
    ["我的申诉记录", "GET", "/api/graduation/appeals/my", "无", "是"],
    ["申诉处理分页", "GET", "/api/graduation/appeals/page", "page、size、status", "是"],
    ["处理申诉", "POST", "/api/graduation/appeals/{id}/handle", "status、reply", "是"],
    ["查看系统配置", "GET", "/api/settings", "无", "是"],
    ["保存系统配置", "PUT", "/api/settings", "配置键值映射", "是"],
    ["新增用户账号", "POST", "/api/users", "username、realName、roleCode、deptId", "是"],
    ["删除用户账号", "DELETE", "/api/users/{id}", "id", "是"],
    ["角色及其权限", "GET", "/api/roles", "无", "是"],
    ["全部权限码", "GET", "/api/roles/permissions", "无", "是"],
    ["保存角色权限", "PUT", "/api/roles/{roleCode}/permissions", "codes[]", "是"],
    ["查看审批环节", "GET", "/api/approval/stages", "无", "是"],
    ["保存审批环节", "PUT", "/api/approval/stages", "环节列表", "是"],
    ["上传异动附件", "POST", "/api/attachments/{changeId}", "MultipartFile file", "是"],
    ["异动附件列表", "GET", "/api/attachments/{changeId}", "changeId", "是"],
    ["下载异动附件", "GET", "/api/attachments/download/{attachmentId}", "attachmentId", "是"],
    ["删除异动附件", "DELETE", "/api/attachments/{attachmentId}", "attachmentId", "是"],
    ["上传学生照片", "POST", "/api/students/{id}/photo", "MultipartFile file", "是"],
    ["查看学生照片", "GET", "/api/students/{id}/photo", "id", "是"],
    ["办理学生归档", "POST", "/api/students/{id}/archive", "archiveType、reason", "是"],
    ["学生归档记录", "GET", "/api/students/{id}/archives", "id", "是"],
]

PAGES = [
    ["UI-16", "操作日志", "/logs", "登录与业务操作记录，按账号/动作/日期筛选", "管理员与教务"],
    ["UI-17", "角色权限", "/roles", "角色-权限矩阵，勾选保存即时生效", "仅管理员"],
    ["UI-18", "系统设置", "/settings", "预警阈值与异动审批环节配置", "仅管理员"],
    ["UI-19", "我的毕业预审", "/my-graduation", "查看本人预审结果、提交申诉、查看回复", "学生"],
]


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


def set_par(p, text):
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


# ==================== 需求说明书 ====================
d = docx.Document(REQ)
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if "功能名称" in hdr:
        for row in FEATURES:
            append_row(t, row)
        LOG.append(f"需求·功能明细 -> {len(t.rows)-1} 条")
    elif hdr[:2] == ["编号", "接口名称"]:
        n = 41
        for a in APIS:
            append_row(t, ["API-%d" % n] + a)
            n += 1
        LOG.append(f"需求·接口 -> {len(t.rows)-1} 个")
    elif "页面名称" in hdr:
        for row in PAGES:
            append_row(t, row)
        LOG.append(f"需求·页面 -> {len(t.rows)-1} 个")
    elif t.rows[0].cells[0].text.strip() == "序号" and "表名" in str(t.rows[0].cells[1].text):
        for row in TABLES:
            append_row(t, row)
        LOG.append(f"需求·数据表 -> {len(t.rows)-1} 张")
    elif hdr[:2] == ["编号", "验收标准"]:
        append_row(t, ["9", "登录与所有增删改、审批、导出操作均有操作日志；关键操作可按账号/动作/日期查询", "演示 + 截图"])
        append_row(t, ["10", "角色权限可在界面配置；按院系隔离的数据只显示本院；归档学籍只读", "演示 + 截图"])
        LOG.append(f"需求·验收 -> {len(t.rows)-1} 条")

for p in d.paragraphs:
    if "前端共" in p.text and "个页面" in p.text:
        set_par(p, "前端共 19 个页面，采用「登录页 + 主框架 + 内容区」的结构：登录成功后进入主框架，左侧为固定导航，右侧按路由切换内容区，未登录访问任何页面都会被重定向到登录页。页面采用浅蓝")
        break
    elif "系统共 17 张表" in p.text:
        set_par(p, p.text.replace("系统共 17 张表", "系统共 26 张表").replace("13 个核心实体", "13 个核心实体"))
d.save(REQ)

# ==================== 设计说明书 ====================
d = docx.Document(DES)
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["模块编号", "模块名称"]:
        append_row(t, ["M10", "留痕与日志", "操作日志、成绩留痕、预警处理留痕", "谭程"])
        append_row(t, ["M11", "批量导入", "学生/教师/成绩/用户 Excel 模板与导入", "谭程"])
        append_row(t, ["M12", "规则与设置", "预警阈值、审批环节、成绩发布", "谭程"])
        append_row(t, ["M13", "角色与数据权限", "RBAC 三表、院系数据隔离", "谭程"])
        append_row(t, ["M14", "档案与附件", "档案扩展与脱敏、照片、归档、异动附件", "司宾凯"])
        LOG.append(f"设计·模块 -> {len(t.rows)-1} 个")
    elif hdr[:2] == ["编号", "接口名称"]:
        n = 41
        for a in APIS:
            append_row(t, ["API-%d" % n] + a)
            n += 1
        LOG.append(f"设计·接口 -> {len(t.rows)-1} 个")
    elif "页面名称" in hdr:
        for row in PAGES:
            append_row(t, row)
        LOG.append(f"设计·页面 -> {len(t.rows)-1} 个")
    elif t.rows[0].cells[0].text.strip() == "序号" and "表名" in str(t.rows[0].cells[1].text):
        for row in TABLES:
            append_row(t, row)
        LOG.append(f"设计·数据表 -> {len(t.rows)-1} 张")
    elif hdr[:2] == ["用例编号", "用例名称"]:
        append_row(t, ["UC-10", "操作日志审计", "管理员 / 教务", "已产生业务操作", "按账号或动作查询日志 → 查看参数与 IP", "可追溯操作"])
        append_row(t, ["UC-11", "批量导入", "教务 / 管理员", "已下载模板并填写", "上传 xlsx → 查看成功/失败统计与错误行", "有效行入库"])
        append_row(t, ["UC-12", "成绩发布", "任课老师 / 教务", "老师已录入或修改成绩", "老师改分后为未发布 → 教务按课程学期发布 → 学生可见", "学生端可见新成绩"])
        append_row(t, ["UC-13", "毕业归档", "教务 / 管理员", "学生预审通过或状态为退学", "填写归档说明 → 归档 → 学籍只读并留记录", "归档完成"])
        LOG.append(f"设计·用例 -> {len(t.rows)-1} 条")

for p in d.paragraphs:
    if p.text.startswith("已完成："):
        set_par(p, "已完成：需求说明书中 19 项高优先级功能全部实现。除登录鉴权、权限控制、学籍增删改查与详情、异动三级审批、"
                    "学分与 GPA、毕业预审、学业预警、驾驶舱统计外，第 1–5 批扩展补齐了：操作日志全量记录与查询、成绩修改留痕与增删、"
                    "预警处理留痕、异动撤回/删除、密码复杂度与旧令牌失效、成绩发布与多轮成绩、预警阈值配置、预审公开与申诉、"
                    "用户增删与批量导入、角色权限三表配置、院系数据隔离、审批流配置、学生档案扩展与脱敏、照片、毕业/退学归档、异动附件。")
    elif p.text.startswith("未完成或待完善"):
        set_par(p, "未完成或待完善：① 院系/专业/班级/课程/培养方案仍为只读下拉，未做维护界面；"
                    "② 通知只有站内信，未接入邮件/短信；③ 无 HTTPS、多环境配置、备份脚本与监控等生产化配套（第 6 批，本次未做）；"
                    "④ 导出为内存生成，超大数据量有风险；⑤ 无单元测试与自动化测试。")
d.save(DES)

# ==================== 关于代码导览 ====================
d = docx.Document(ABOUT)
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["方法", "路径"]:
        existing = 41
        n = 41
        for a in APIS:
            append_row(t, [a[1], a[2], a[0], a[4]])
            n += 1
        break
for p in d.paragraphs:
    if "接口清单（" in p.text:
        set_par(p, "四、接口清单（75 个，另有 5 个 Knife4j 分组）")
        break
# 追加一段说明
d.add_paragraph().add_run("说明：第 1–5 批新增模块包括 操作日志、批量导入、系统设置、角色权限、我的毕业预审、异动附件、学生档案扩展与归档。"
                          "管理员账号多一个「角色权限」菜单；教务账号可设所属院系看本院数据；学生/教师首次登录必须改密（至少 8 位并含字母数字）。")
d.save(ABOUT)

io.open(r"D:\JavaClass\Final_Project\tools\_patch_docs_v6_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
