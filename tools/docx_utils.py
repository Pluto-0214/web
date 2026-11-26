# -*- coding: utf-8 -*-
"""python-docx 填充模板的通用工具：保留模板原有字体、字号与表格边框。"""
import copy
import os

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, Inches, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph


# ---------------------------------------------------------------- 段落
def set_text(p, text):
    """替换段落文字，保留第一个 run 的字体格式，删掉其余 run。"""
    if not p.runs:
        p.add_run(text)
        return p
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    return p


def style_run(run, size=12, bold=False, font_cn="宋体", font_en="Times New Roman", color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = font_en
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), font_cn)
    rfonts.set(qn("w:ascii"), font_en)
    rfonts.set(qn("w:hAnsi"), font_en)
    if color:
        run.font.color.rgb = RGBColor(*color)


def clone_par_after(anchor, template=None):
    """在 anchor 段落后插入一个空段落（复制 template 的段落属性）。"""
    tpl = template if template is not None else anchor
    new_p = copy.deepcopy(tpl._p)
    anchor._p.addnext(new_p)
    # 清掉复制过来的内容（保留 pPr）
    for child in list(new_p):
        if child.tag != qn("w:pPr"):
            new_p.remove(child)
    return Paragraph(new_p, anchor._parent)


def add_body(anchor, text, size=12, bold=False, indent=True, align=None,
             font_cn="宋体", font_en="Times New Roman", space_after=6, template=None):
    """插入正文段落：默认首行缩进 2 字符、宋体小四（12pt）。"""
    p = clone_par_after(anchor, template)
    r = p.add_run(text)
    style_run(r, size=size, bold=bold, font_cn=font_cn, font_en=font_en)
    pf = p.paragraph_format
    pf.first_line_indent = Pt(size * 2) if indent else Pt(0)
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.5
    if align is not None:
        p.alignment = align
    return p


def add_caption(anchor, text, size=10.5):
    p = clone_par_after(anchor)
    r = p.add_run(text)
    style_run(r, size=size, bold=False, font_cn="宋体")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(12)
    return p


def add_picture(anchor, path, width_in=5.6, caption=None):
    p = clone_par_after(anchor)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run()
    run.add_picture(path, width=Inches(width_in))
    if caption:
        add_caption(p, caption)
        return p
    return p


def delete_par(p):
    p._element.getparent().remove(p._element)


# ---------------------------------------------------------------- 表格
def _cell_set_text(cell, text, size, bold=False):
    text = "" if text is None else str(text)
    p = cell.paragraphs[0]
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
        style_run(p.runs[0], size=size, bold=bold, font_cn="宋体")
    else:
        r = p.add_run(text)
        style_run(r, size=size, bold=bold, font_cn="宋体")
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.0


def fill_table(tbl, rows, size=9.5, header_bold=True):
    """按行填充表格：第 0 行是表头，其余行复制模板行生成。"""
    if not rows:
        return tbl
    n_cols = len(tbl.columns)

    # 只保留表头 + 一行模板
    while len(tbl.rows) > 1:
        tbl._tbl.remove(tbl.rows[-1]._tr)

    tpl_tr = copy.deepcopy(tbl.rows[0]._tr)

    # 表头：标记为重复标题行，跨页时自动重复
    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        th = trPr.makeelement(qn("w:tblHeader"), {})
        trPr.append(th)
    for i, val in enumerate(rows[0][:n_cols]):
        _cell_set_text(tbl.rows[0].cells[i], val, size, bold=header_bold)

    for row in rows[1:]:
        new_tr = copy.deepcopy(tpl_tr)
        tbl._tbl.append(new_tr)
        tr = tbl.rows[-1]
        # 行内容不跨页断开，避免一个单元格被切成两半
        _trPr = tr._tr.get_or_add_trPr()
        if _trPr.find(qn("w:cantSplit")) is None:
            _trPr.append(_trPr.makeelement(qn("w:cantSplit"), {}))
        for i in range(n_cols):
            val = row[i] if i < len(row) else ""
            _cell_set_text(tr.cells[i], val, size)

    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    return tbl


def clone_table_after(anchor_el, src_tbl, parent):
    new_tbl = copy.deepcopy(src_tbl._tbl)
    anchor_el.addnext(new_tbl)
    return Table(new_tbl, parent)


def set_col_widths(tbl, widths_in):
    """固定列宽：必须关掉自动调整，否则 Word 会按内容重新分配。"""
    tbl.autofit = False
    tbl.allow_autofit = False
    for row in tbl.rows:
        for i, w in enumerate(widths_in):
            if i < len(row.cells):
                row.cells[i].width = Inches(w)
    for i, w in enumerate(widths_in):
        if i < len(tbl.columns):
            tbl.columns[i].width = Inches(w)


# ---------------------------------------------------------------- 杂项
def find_par(doc, needle):
    for p in doc.paragraphs:
        if needle in p.text:
            return p
    raise KeyError("找不到段落：%s" % needle)


def find_table(doc, needle, col=0):
    for t in doc.tables:
        try:
            if needle in t.rows[0].cells[col].text:
                return t
        except Exception:
            continue
    raise KeyError("找不到表格：%s" % needle)
