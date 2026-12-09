import copy
import docx
from docx.shared import Pt

REQ = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统需求说明书.docx"
DES = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统分析设计说明书.docx"
ABOUT = r"D:\JavaClass\Final_Project\交付文档\关于代码导览.docx"

PAGE_ROW_REQ = ["UI-09", "用户管理", "/users", "账号列表、角色下拉、启停用开关、重置密码、解锁", "仅系统管理员"]
PAGE_ROW_DES = ["UI-09", "用户管理", "/users", "账号列表、角色下拉、启停用、重置密码", "仅管理员"]

API_ROWS = [
    ["GET", "/api/users/page", "账号分页查询", "是"],
    ["PUT", "/api/users/{id}", "修改角色 / 启停用", "是"],
    ["POST", "/api/users/{id}/reset-password", "重置密码为 123456", "是"],
    ["POST", "/api/users/{id}/unlock", "解除账号锁定", "是"],
]


def append_row(tbl, values):
    new_tr = copy.deepcopy(tbl.rows[-1]._tr)
    tbl._tbl.append(new_tr)
    row = tbl.rows[-1]
    for i, val in enumerate(values):
        cell = row.cells[i]
        p = cell.paragraphs[0]
        if p.runs:
            p.runs[0].text = str(val)
            for r in p.runs[1:]:
                r._r.getparent().remove(r._r)
        else:
            p.add_run(str(val))
        for r in cell.paragraphs[0].runs:
            r.font.size = Pt(8.5)


# ---------- 需求说明书：页面清单 + 页面数 ----------
d = docx.Document(REQ)
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if "页面名称" in hdr:
        if not any("用户管理" in r.cells[1].text for r in t.rows):
            append_row(t, PAGE_ROW_REQ)
        break
for p in d.paragraphs:
    if "前端共 8 个页面" in p.text:
        p.runs[0].text = p.text.replace("前端共 8 个页面", "前端共 9 个页面")
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
d.save(REQ)

# ---------- 设计报告：页面结构表 ----------
d = docx.Document(DES)
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if "页面名称" in hdr:
        if not any("用户管理" in r.cells[1].text for r in t.rows):
            append_row(t, PAGE_ROW_DES)
        break
d.save(DES)

# ---------- 关于代码导览：接口清单补 4 行 ----------
d = docx.Document(ABOUT)
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["方法", "路径"]:
        has = any("/api/users" in r.cells[1].text for r in t.rows)
        if not has:
            for row in API_ROWS:
                append_row(t, row)
        break
# 标题里的接口数量
for p in d.paragraphs:
    if "接口清单（23 个）" in p.text:
        p.runs[0].text = p.text.replace("23 个", "27 个")
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
d.save(ABOUT)

print("文档已更新：页面清单 +1、接口清单 +4、页面数 9")
