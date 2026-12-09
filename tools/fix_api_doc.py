import copy
import docx
from docx.shared import Pt

REQ = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统需求说明书.docx"
ABOUT = r"D:\JavaClass\Final_Project\交付文档\关于代码导览.docx"

REQ_ROWS = [
    ["API-23", "预警处理", "POST", "/api/warnings/{id}/handle", "id", "是"],
    ["API-24", "导出毕业审核结果", "GET", "/api/export/graduation", "result、keyword", "是"],
    ["API-25", "账号分页查询", "GET", "/api/users/page", "page、size、keyword、roleCode", "是"],
    ["API-26", "修改角色 / 启停用", "PUT", "/api/users/{id}", "roleCode、status", "是"],
    ["API-27", "重置密码", "POST", "/api/users/{id}/reset-password", "id", "是"],
    ["API-28", "解除账号锁定", "POST", "/api/users/{id}/unlock", "id", "是"],
]
ABOUT_ROW = ["POST", "/api/warnings/{id}/handle", "预警处理", "是"]


def append_row(tbl, values, size=8):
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
            r.font.size = Pt(size)


def repl(par, old, new):
    if old in par.text:
        par.runs[0].text = par.text.replace(old, new)
        for r in par.runs[1:]:
            r._r.getparent().remove(r._r)
        return True
    return False


# ---------- 需求说明书 ----------
d = docx.Document(REQ)
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["编号", "接口名称"]:
        if not any("/api/users" in r.cells[3].text for r in t.rows):
            for row in REQ_ROWS:
                append_row(t, row)
        break
for p in d.paragraphs:
    repl(p, "系统提供 22 个 RESTful 接口", "系统提供 28 个 RESTful 接口")
d.save(REQ)

# ---------- 关于代码导览 ----------
d = docx.Document(ABOUT)
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["方法", "路径"]:
        if not any("warnings/{id}/handle" in r.cells[1].text for r in t.rows):
            append_row(t, ABOUT_ROW)
        break
for p in d.paragraphs:
    repl(p, "接口清单（27 个）", "接口清单（28 个）")
d.save(ABOUT)
print("接口清单已补齐：需求 28 条、导览 28 条")
