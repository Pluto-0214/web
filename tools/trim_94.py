import subprocess
import sys

import docx

sys.path.insert(0, r"D:\JavaClass\Final_Project\tools")
from docx_utils import fill_table, set_col_widths

DES = r"D:\JavaClass\Final_Project\交付文档\第4组谭程云橙教育系统分析设计说明书.docx"
REPO = r"D:\JavaClass\Final_Project"
N = 10

log = subprocess.run(["git", "-C", REPO, "log", "--date=format:%Y-%m-%d %H:%M",
                      "--pretty=format:%h|%ad|%an|%s", "-n", str(N)],
                     capture_output=True, text=True, encoding="utf-8").stdout.strip().splitlines()
rows = [["序号", "提交", "时间", "提交说明"]]
for i, line in enumerate(reversed(log), 1):
    h, dt, an, s = line.split("|", 3)
    rows.append([str(i), h, dt, s if an == "谭程" else s + "（" + an + "）"])

d = docx.Document(DES)
for t in d.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["序号", "提交"]:
        fill_table(t, rows, size=8)
        set_col_widths(t, [0.5, 0.8, 1.3, 3.15])
        break
d.save(DES)
print("9.4 精简为", len(rows) - 1, "行")
