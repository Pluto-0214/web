import copy
import docx
from docx.shared import Pt

FILES = [
    r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统需求说明书.docx",
    r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统分析设计说明书.docx",
]
ROW = ["导出", "Apache POI", "5.2.5", "生成 .xlsx 报表：表头样式、冻结首行、列宽自适应"]

for path in FILES:
    d = docx.Document(path)
    for t in d.tables:
        hdr = [c.text.strip() for c in t.rows[0].cells]
        if hdr[:2] == ["层次", "技术"]:
            if any("POI" in r.cells[1].text for r in t.rows):
                break
            new_tr = copy.deepcopy(t.rows[-1]._tr)
            t._tbl.append(new_tr)
            row = t.rows[-1]
            for i, val in enumerate(ROW):
                cell = row.cells[i]
                p = cell.paragraphs[0]
                if p.runs:
                    p.runs[0].text = val
                    for r in p.runs[1:]:
                        r._r.getparent().remove(r._r)
                else:
                    p.add_run(val)
                for r in cell.paragraphs[0].runs:
                    r.font.size = Pt(9)
            break
    d.save(path)
    print("已补充 POI 行:", path.split("\\")[-1])
