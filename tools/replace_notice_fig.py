# -*- coding: utf-8 -*-
"""把 6.2 的图 6-5（通知中心）替换成辅导员视角的真实截图。"""
import docx
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

DES = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统分析设计说明书.docx"
IMG = r"E:\DeepWork\ui\v2\09-notices-counselor.png"

d = docx.Document(DES)
ps = d.paragraphs
cap5 = next(p for p in ps if p.text.strip().startswith("图 6-5"))

# 找到图 6-5 题注前面紧邻的图片段落
prev = cap5._p.getprevious()
while prev is not None and not prev.findall('.//' + qn('w:drawing')):
    prev = prev.getprevious()

from docx.text.paragraph import Paragraph

pic_par = Paragraph(prev, cap5._parent)
# 清空旧图并换新图
for r in list(pic_par.runs):
    r._r.getparent().remove(r._r)
pic_par.add_run().add_picture(IMG, width=Inches(5.6))
pic_par.paragraph_format.keep_with_next = True

d.save(DES)
print("图 6-5 已替换为辅导员视角截图")
