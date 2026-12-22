# -*- coding: utf-8 -*-
"""补 9.1 完成情况、6.2 截图、导览接口表。"""
import copy
import io

import docx
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.table import Table

DES = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统分析设计说明书.docx"
ABOUT = r"D:\JavaClass\Final_Project\交付文档\关于代码导览.docx"
FIGS = r"E:\DeepWork\ui\v2"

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


def set_text(p, text):
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


# ==================== 设计报告：9.1 ====================
d = docx.Document(DES)
for p in d.paragraphs:
    if p.text.startswith("已完成："):
        set_text(p, "已完成：需求说明书中 18 项高优先级功能全部实现。除原有的登录鉴权、权限控制、学籍增删改查与详情、"
                    "异动申请与审核、学分与 GPA、毕业预审、学业预警、驾驶舱统计外，本轮扩展补齐了教师体系（任课老师 / 辅导员两类、"
                    "工号按 142800001 顺延自动生成）、教师管理、成绩录入与查询、站内通知中心，以及学生与教师首次登录强制改密；"
                    "异动审批由两级升级为「学生提交 → 辅导员审核 → 院系教务终审 → 归档」三级链路，每一步自动推送站内通知。")
        LOG.append("9.1 已完成段已更新")
    elif p.text.startswith("未完成或待完善"):
        set_text(p, "未完成或待完善：① 院系/专业/班级等基础数据仍只提供只读下拉，未做维护界面；"
                    "② 操作日志只记录登录动作，尚未提供日志查询页；"
                    "③ 权限仍为「角色—权限码」的常量映射，未做成可配置的用户-角色-权限三表模型；"
                    "④ 导出只支持学籍名册与毕业审核结果两类固定模板；"
                    "⑤ 通知只支持站内信，未接入邮件或短信通道。")
        LOG.append("9.1 未完成段已更新")

# ==================== 设计报告：6.2 增加两张截图 ====================
sectPr = d._body._element.find(qn("w:sectPr"))
last_cap = None
for p in d.paragraphs:
    if p.text.strip().startswith("图 6-3"):
        last_cap = p
        break


def add_picture_after(anchor_p, img, width_in, caption):
    p = anchor_p.insert_paragraph_before("")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run()
    run.add_picture(img, width=Inches(width_in))
    cap = anchor_p.insert_paragraph_before("")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.first_line_indent = Pt(0)
    r = cap.add_run(caption)
    r.font.size = Pt(10.5)
    r.font.name = "Times New Roman"
    rpr = r._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), "宋体")
    return p, cap


if last_cap is not None:
    # 在「图 6-3」题注之后依次插入：图 6-4 成绩录入、图 6-5 通知中心
    after = last_cap
    p4 = after.insert_paragraph_before("")
    p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p4.paragraph_format.first_line_indent = Pt(0)
    p4.add_run().add_picture(FIGS + r"\04-teacher-scores.png", width=Inches(5.6))
    cap4 = after.insert_paragraph_before("")
    cap4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap4.paragraph_format.first_line_indent = Pt(0)
    r4 = cap4.add_run("图 6-4  成绩录入界面实际运行截图（任课老师视角，只显示学号与分数）")
    r4.font.size = Pt(10.5)
    rpr = r4._element.get_or_add_rPr()
    rf = rpr.makeelement(qn("w:rFonts"), {})
    rf.set(qn("w:eastAsia"), "宋体")
    rpr.append(rf)

    # 通知中心截图插到 6-4 题注之后
    p5 = cap4.insert_paragraph_before("")
    p5.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p5.paragraph_format.first_line_indent = Pt(0)
    p5.add_run().add_picture(FIGS + r"\08-notices-admin.png", width=Inches(5.6))
    cap5 = cap4.insert_paragraph_before("")
    cap5.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap5.paragraph_format.first_line_indent = Pt(0)
    r5 = cap5.add_run("图 6-5  通知中心实际运行截图（异动流转与学业预警推送）")
    r5.font.size = Pt(10.5)
    rpr = r5._element.get_or_add_rPr()
    rf = rpr.makeelement(qn("w:rFonts"), {})
    rf.set(qn("w:eastAsia"), "宋体")
    rpr.append(rf)

    # 让图注与图保持同页
    for p in (p4, p5, cap4):
        p.paragraph_format.keep_with_next = True

    LOG.append("6.2 已补图 6-4 / 6-5")

d.save(DES)

# ==================== 关于代码导览：接口表补 13 行 ====================
d = docx.Document(ABOUT)
api_rows = [
    ["POST", "/api/auth/change-password", "首次登录改密 / 自助改密", "是"],
    ["GET", "/api/teachers/page", "教师分页查询", "是"],
    ["POST", "/api/teachers", "新增教师（工号自动顺延）", "是"],
    ["PUT", "/api/teachers/{id}/status", "教师启停用", "是"],
    ["POST", "/api/teachers/{id}/reset-password", "重置教师密码", "是"],
    ["GET", "/api/scores/courses", "任课老师课程列表", "是"],
    ["GET", "/api/scores/entry", "录分表（仅学号与分数）", "是"],
    ["POST", "/api/scores/{scoreId}", "保存成绩并重算绩点", "是"],
    ["GET", "/api/scores/page", "成绩查询（辅导员限本班）", "是"],
    ["GET", "/api/notifications/my", "我的通知", "是"],
    ["POST", "/api/notifications/{id}/read", "标记通知已读", "是"],
    ["POST", "/api/notifications/read-all", "全部标记已读", "是"],
    ["POST", "/api/status-changes/{id}/teacher-audit", "辅导员审核", "是"],
]
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["方法", "路径"]:
        if not any("/api/teachers" in r.cells[1].text for r in t.rows):
            for r in api_rows:
                append_row(t, r)
        LOG.append(f"导览·接口表 -> {len(t.rows)-1} 行")
        break

for p in d.paragraphs:
    if "接口清单（" in p.text:
        set_text(p, "四、接口清单（41 个）")
        LOG.append("导览·接口数量标题已更新")
        break

d.save(ABOUT)

io.open(r"D:\JavaClass\Final_Project\tools\_doc_sync_log2.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("ok")
