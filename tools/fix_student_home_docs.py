import io

import docx

REQ = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统需求说明书.docx"
DES = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统分析设计说明书.docx"
TXTS = [r"D:\JavaClass\Final_Project\演示账号.txt",
        r"D:\JavaClass\Final_Project\交付文档\演示账号.txt"]


def set_cell(cell, text):
    p = cell.paragraphs[0]
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
    else:
        p.add_run(text)


# ---------- 演示账号.txt ----------
for path in TXTS:
    s = io.open(path, encoding="utf-8").read()
    s = s.replace("   权限：驾驶舱、我的学籍（只能看本人档案）", "   权限：仅「我的学籍」（只能看本人档案，没有驾驶舱）")
    s = s.replace("- 学生登录后只能看到「驾驶舱 / 我的学籍」，访问其他页面会被路由守卫拦截，",
                  "- 学生登录后首页就是「我的学籍」，侧边栏也只有这一项；访问 /dashboard、/students 等页面\n  会被路由守卫拦截，")
    io.open(path, "w", encoding="utf-8", newline="\n").write(s)

# ---------- 需求说明书：页面表 UI-02 备注 ----------
d = docx.Document(REQ)
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if "页面名称" in hdr:
        for row in t.rows:
            if row.cells[1].text.strip() == "驾驶舱":
                set_cell(row.cells[-1], "首页，仅管理员 / 教务 / 教师")
                print("需求·UI-02 备注已更新")
        break
d.save(REQ)

# ---------- 设计说明书：UC-01 流程里的跳转 ----------
d = docx.Document(DES)
changed = 0
for t in d.tables:
    for row in t.rows:
        for cell in row.cells:
            if "跳转驾驶舱" in cell.text:
                set_cell(cell, cell.text.replace("跳转驾驶舱", "跳转到有权限的首页（管理员/教师→驾驶舱，学生→我的学籍）"))
                changed += 1
d.save(DES)
print("设计·UC-01 跳转描述更新:", changed)
