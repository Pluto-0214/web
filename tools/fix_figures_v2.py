# -*- coding: utf-8 -*-
"""修正 6.2 插图顺序：图 6-3(驾驶舱) → 图 6-4(成绩录入) → 图 6-5(通知中心)，图与题注相邻。"""
import docx
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

DES = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统分析设计说明书.docx"
FIGS = r"E:\DeepWork\ui\v2"

d = docx.Document(DES)
ps = d.paragraphs

# 定位 6.2 的图片与题注
start = next(i for i, p in enumerate(ps) if p.text.strip().startswith("6.2"))
target = [p for p in ps[start:] if p.text.strip().startswith(("图 6-3", "图 6-4", "图 6-5"))]
pics = [p for p in ps[start:] if p._p.findall('.//' + qn('w:drawing'))]

# 删除：两张新图（最后两张）+ 三个题注
for p in target:
    p._p.getparent().remove(p._p)

# 现在剩下的图片顺序：登录、驾驶舱、成绩录入、通知中心（后两张是待重排的）
new_pics = pics[-2:]
# 先删掉这两张图所在的段落，稍后按正确顺序重建
for p in new_pics:
    p._p.getparent().remove(p._p)

anchor = [p for p in d.paragraphs if p._p.findall('.//' + qn('w:drawing'))][-1]


def make_pic(path, width=5.6):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.add_run().add_picture(path, width=Inches(width))
    return p


def make_cap(text):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    r = p.add_run(text)
    r.font.size = Pt(10.5)
    r.font.name = "Times New Roman"
    rpr = r._element.get_or_add_rPr()
    rf = rpr.makeelement(qn("w:rFonts"), {})
    rf.set(qn("w:eastAsia"), "宋体")
    rpr.append(rf)
    return p


# 按 图6-3 → 图6-4 → 图6-5 的顺序接在驾驶舱图片之后
items = [
    make_cap("图 6-3  驾驶舱实际运行截图（KPI 与四组图表）"),
    make_pic(FIGS + r"\04-teacher-scores.png"),
    make_cap("图 6-4  成绩录入界面实际运行截图（任课老师视角，只显示学号与分数）"),
    make_pic(FIGS + r"\08-notices-admin.png"),
    make_cap("图 6-5  通知中心实际运行截图（异动流转与学业预警推送）"),
]
for p in items:
    anchor._p.addnext(p._p)
    anchor = p

for p in items:
    p.paragraph_format.keep_with_next = True

d.save(DES)
print("图序已修正")
