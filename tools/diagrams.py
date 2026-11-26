# -*- coding: utf-8 -*-
"""
生成两份课程文档里要插入的插图（PNG）。
风格统一：白底、蔚蓝描边、浅蓝填充、圆角，与前端界面同一套配色。

输出目录：edu-affairs/docs/figures/
"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "figures")
os.makedirs(OUT, exist_ok=True)

F_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
F_REG = "C:/Windows/Fonts/msyh.ttc"

INK = (20, 52, 95)
INK2 = (74, 107, 150)
BLUE = (43, 107, 232)
BLUE_DEEP = (27, 82, 196)
FILL = (242, 248, 255)
FILL2 = (232, 242, 255)
ORANGE = (255, 138, 61)
LIME = (220, 232, 103)
GREY = (138, 163, 196)
WHITE = (255, 255, 255)


def font(size, bold=False):
    return ImageFont.truetype(F_BOLD if bold else F_REG, size)


def text_size(draw, text, f):
    b = draw.textbbox((0, 0), text, font=f)
    return b[2] - b[0], b[3] - b[1]


def wrap(draw, text, f, max_w):
    """按像素宽度粗略折行（中文按字符切）"""
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if draw.textlength(cur + ch, font=f) > max_w and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def box(draw, x, y, w, h, text, fill=FILL, stroke=BLUE, f=None, radius=14, lw=2, color=INK):
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill, outline=stroke, width=lw)
    f = f or font(17)
    lines = wrap(draw, text, f, w - 18)
    total = len(lines) * (f.size + 6)
    ty = y + (h - total) / 2
    for ln in lines:
        lw_ = draw.textlength(ln, font=f)
        draw.text((x + (w - lw_) / 2, ty), ln, font=f, fill=color)
        ty += f.size + 6


def ellipse(draw, cx, cy, rx, ry, text, f=None, fill=WHITE, stroke=BLUE, lw=2):
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=stroke, width=lw)
    f = f or font(15)
    tw = draw.textlength(text, font=f)
    draw.text((cx - tw / 2, cy - f.size / 2 - 2), text, font=f, fill=INK)


def line(draw, pts, color=GREY, width=2, dash=False, arrow=False):
    pts = [(int(x), int(y)) for x, y in pts]
    width = max(1, int(round(width)))
    if dash:
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            dist = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
            steps = max(1, int(dist // 10))
            for k in range(0, steps, 2):
                t1, t2 = k / steps, min((k + 1) / steps, 1)
                draw.line([x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1,
                           x1 + (x2 - x1) * t2, y1 + (y2 - y1) * t2], fill=color, width=width)
    else:
        draw.line(pts, fill=color, width=width, joint="curve")
    if arrow:
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        ang = __import__("math").atan2(y2 - y1, x2 - x1)
        import math
        L, W = 11, 5.5
        draw.polygon([(int(x2), int(y2)),
                      (int(x2 - L * math.cos(ang) + W * math.sin(ang)), int(y2 - L * math.sin(ang) - W * math.cos(ang))),
                      (int(x2 - L * math.cos(ang) - W * math.sin(ang)), int(y2 - L * math.sin(ang) + W * math.cos(ang)))],
                     fill=color)


def label(draw, x, y, text, f=None, color=INK2, anchor="lm"):
    f = f or font(14)
    draw.text((x, y), text, font=f, fill=color, anchor=anchor)


def canvas(w, h, title=""):
    img = Image.new("RGB", (w, h), WHITE)
    d = ImageDraw.Draw(img)
    if title:
        d.text((28, 20), title, font=font(22, True), fill=BLUE_DEEP)
    return img, d


# ==========================================================================
# 图 1：系统功能结构图
# ==========================================================================
def fig_function():
    modules = [
        ("权限与用户", ["登录鉴权（JWT）", "用户与角色维护", "权限码与菜单控制"]),
        ("学籍管理", ["学籍建档与编辑", "分页与条件查询", "学籍详情（档案/学分/异动）", "我的学籍（数据级权限）"]),
        ("异动审批", ["提交异动申请", "审核（通过/驳回）", "归档与留痕"]),
        ("学分与成绩", ["成绩录入与发布", "学分进度与 GPA", "课程成绩单"]),
        ("毕业与预警", ["毕业资格批量预审", "学业预警生成", "预警处理"]),
        ("统计分析", ["驾驶舱 5 类图表", "报表导出（Excel）"]),
    ]
    row_h = 52
    gap_child = 12
    total = sum(len(m[1]) for m in modules) * (row_h + gap_child) + 60 * len(modules)
    H = max(900, total + 140)
    img, d = canvas(1560, H, "")

    root_w, module_w, child_w = 210, 190, 330
    x_root, x_mod, x_child = 40, 330, 620

    # 先算每个模块的 y 区间
    cur_y = 90
    positions = []
    for name, children in modules:
        group_h = len(children) * (row_h + gap_child) - gap_child
        mod_cy = cur_y + group_h / 2
        positions.append((name, children, cur_y, group_h, mod_cy))
        cur_y += group_h + 60

    root_cy = H / 2
    box(d, x_root, root_cy - 40, root_w, 80, "学生教务\n管理系统", FILL2, BLUE_DEEP, font(19, True))

    for name, children, y0, group_h, mod_cy in positions:
        # 根 → 模块
        line(d, [(x_root + root_w, root_cy), (x_root + root_w + 40, root_cy),
                 (x_root + root_w + 40, mod_cy), (x_mod, mod_cy)], BLUE, 2, arrow=True)
        box(d, x_mod, mod_cy - 26, module_w, 52, name, FILL, BLUE, font(17, True))
        cy = y0
        for ch in children:
            line(d, [(x_mod + module_w, mod_cy), (x_mod + module_w + 30, mod_cy),
                     (x_mod + module_w + 30, cy + row_h / 2), (x_child, cy + row_h / 2)], GREY, 1.6, arrow=True)
            box(d, x_child, cy, child_w, row_h, ch, WHITE, BLUE, font(15))
            cy += row_h + gap_child

    p = os.path.join(OUT, "fig-3-1-function.png")
    img.save(p, dpi=(200, 200))
    return p


# ==========================================================================
# 图 2：用例图（按角色分列，避免连线交叉）
# ==========================================================================
def fig_usecase():
    W, H = 1500, 900
    img, d = canvas(W, H, "")

    cols = [
        ("系统管理员", ["用户与角色维护", "权限码配置", "操作日志查看"]),
        ("教务管理员", ["学籍建档 / 编辑", "学籍异动审核", "毕业资格预审", "学业预警处理", "报表导出（Excel）"]),
        ("教师", ["本班学籍查询", "成绩 / 学分查询"]),
        ("学生", ["我的学籍", "提交异动申请", "学分进度查询"]),
    ]
    cx_list = [215, 570, 925, 1280]

    # 公共用例：登录（放在顶部中间，用一条横向"总线"连到四个角色，避免斜线交叉）
    login_cx, login_cy = 750, 78
    BUS_Y = 132
    ellipse(d, login_cx, login_cy, 96, 32, "登录系统", font(15, True))
    line(d, [(login_cx, login_cy + 32), (login_cx, BUS_Y)], GREY, 1.6)
    line(d, [(215, BUS_Y), (1280, BUS_Y)], GREY, 1.6)

    for (role, uses), cx in zip(cols, cx_list):
        # 参与者
        y = 210
        d.ellipse([cx - 15, y - 62, cx + 15, y - 32], outline=BLUE_DEEP, width=2)
        d.line([cx, y - 32, cx, y + 8], fill=BLUE_DEEP, width=2)
        d.line([cx - 24, y - 18, cx + 24, y - 18], fill=BLUE_DEEP, width=2)
        d.line([cx, y + 8, cx - 17, y + 44], fill=BLUE_DEEP, width=2)
        d.line([cx, y + 8, cx + 17, y + 44], fill=BLUE_DEEP, width=2)
        f = font(16, True)
        tw = d.textlength(role, font=f)
        d.text((cx - tw / 2, y + 50), role, font=f, fill=INK)

        # 角色 → 登录总线
        line(d, [(cx, y - 66), (cx, BUS_Y)], GREY, 1.6)

        # 角色 → 用例：走一条竖向"关联线"，再横向接入每个椭圆，避免穿过其它椭圆
        BUS_X = cx - 168
        last_y = 330 + (len(uses) - 1) * 92
        line(d, [(cx - 26, y - 6), (BUS_X, y - 6), (BUS_X, last_y)], GREY, 1.4)

        uy = 330
        for u in uses:
            ellipse(d, cx, uy, 128, 30, u, font(15))
            line(d, [(BUS_X, uy), (cx - 128, uy)], GREY, 1.4)
            uy += 92

    label(d, 60, 856, "说明：登录系统为四个角色共有用例；其余用例按角色分列归属，连线经统一关联线接入，避免交叉。详细用例规约见表 2-2。",
          font(14), INK2)

    p = os.path.join(OUT, "fig-3-2-usecase.png")
    img.save(p, dpi=(200, 200))
    return p


# ==========================================================================
# 图 3：ER 图（实体—联系一览，含属性与基数）
# ==========================================================================
def fig_er():
    ENT = {
        "department": ("院系", ["id", "dept_code", "dept_name"]),
        "major": ("专业", ["id", "major_code", "major_name", "dept_id"]),
        "class_info": ("班级", ["id", "class_name", "major_id", "grade"]),
        "student": ("学生", ["id", "student_no", "name", "class_id", "status"]),
        "training_plan": ("培养方案", ["id", "major_id", "grade", "total_credit"]),
        "course": ("课程", ["id", "course_no", "course_name", "credit"]),
        "plan_course": ("方案课程", ["id", "plan_id", "course_id", "course_type"]),
        "score": ("成绩", ["id", "student_id", "course_id", "total_score"]),
        "status_change": ("学籍异动", ["id", "student_id", "change_type", "status"]),
        "graduation_audit": ("毕业审核", ["id", "student_id", "plan_id", "result"]),
        "warning_record": ("学业预警", ["id", "student_id", "warning_type"]),
    }
    rels = [
        ("department", "开设", "1:n", "major"),
        ("major", "举办", "1:n", "class_info"),
        ("class_info", "辖属", "1:n", "student"),
        ("major", "制定", "1:n", "training_plan"),
        ("training_plan", "包含", "1:n", "plan_course"),
        ("course", "被选入", "1:n", "plan_course"),
        ("student", "取得", "1:n", "score"),
        ("course", "考核", "1:n", "score"),
        ("student", "发起", "1:n", "status_change"),
        ("student", "触发", "1:n", "warning_record"),
        ("student", "参审", "1:n", "graduation_audit"),
        ("training_plan", "依据", "1:n", "graduation_audit"),
    ]

    BW, BH = 208, 142
    COL_W = 600
    ROW_H = 158
    W, H = 60 + COL_W * 2 + 40, 120 + ROW_H * 6 + 110
    img, d = canvas(W, H, "")

    def draw_entity(name, x, y):
        title, attrs = ENT[name]
        d.rounded_rectangle([x, y, x + BW, y + BH], radius=12, fill=WHITE, outline=BLUE, width=2)
        d.rounded_rectangle([x, y, x + BW, y + 34], radius=12, fill=FILL2, outline=BLUE, width=2)
        d.rectangle([x, y + 22, x + BW, y + 34], fill=FILL2)
        f = font(15, True)
        tw = d.textlength(title, font=f)
        d.text((x + (BW - tw) / 2, y + 7), title, font=f, fill=BLUE_DEEP)
        ty = y + 42
        for a in attrs:
            d.text((x + 12, ty), a, font=font(12), fill=INK2)
            ty += 17

    for i, (a, verb, card, b) in enumerate(rels):
        col, row = i % 2, i // 2
        x0 = 60 + col * COL_W
        y0 = 110 + row * ROW_H
        draw_entity(a, x0, y0)
        draw_entity(b, x0 + 352, y0)

        # 联系菱形
        dx, dy = x0 + 280, y0 + BH / 2
        d.polygon([(dx, dy - 30), (dx + 44, dy), (dx, dy + 30), (dx - 44, dy)],
                  fill=(255, 247, 240), outline=ORANGE, width=2)
        f = font(13, True)
        tw = d.textlength(card, font=f)
        d.text((dx - tw / 2, dy - 9), card, font=f, fill=(201, 84, 26))
        f2 = font(12)
        tw2 = d.textlength(verb, font=f2)
        d.text((dx - tw2 / 2, dy + 44), verb, font=f2, fill=INK2)

        # 两侧连线
        line(d, [(x0 + BW + 2, dy), (dx - 44, dy)], GREY, 1.6)
        line(d, [(dx + 44, dy), (x0 + 352 - 2, dy)], GREY, 1.6)

    # 多对多拆解说明
    y = H - 92
    d.rounded_rectangle([60, y, W - 60, y + 62], radius=12, fill=FILL, outline=BLUE, width=1)
    d.text((80, y + 10), "多对多联系的拆解：", font=font(14, True), fill=BLUE_DEEP)
    d.text((80, y + 34), "培养方案 m : n 课程 → 拆为中间表 plan_course；学生 m : n 课程 → 由 score 承载（学生 + 课程 + 学期唯一）。",
           font=font(13), fill=INK)

    p = os.path.join(OUT, "fig-4-1-er.png")
    img.save(p, dpi=(200, 200))
    return p


# ==========================================================================
# 图 5：学籍异动审批流程图
# ==========================================================================
def fig_flow():
    W, H = 1500, 700
    img, d = canvas(W, H, "")

    # 主链路
    box(d, 60, 230, 180, 80, "学生提交申请", WHITE, BLUE, font(16, True))
    box(d, 300, 230, 180, 80, "草稿\nDRAFT", WHITE, BLUE, font(16, True))
    box(d, 540, 230, 190, 80, "待审核\nPENDING", WHITE, BLUE, font(16, True))

    line(d, [(240, 270), (300, 270)], BLUE_DEEP, 2, arrow=True)
    line(d, [(480, 270), (540, 270)], BLUE_DEEP, 2, arrow=True)
    label(d, 492, 250, "提交", font(13))

    # 判定菱形
    dx, dy = 830, 270
    d.polygon([(dx, dy - 62), (dx + 76, dy), (dx, dy + 62), (dx - 76, dy)],
              fill=(255, 247, 240), outline=ORANGE, width=2)
    for i, t in enumerate(["审核", "通过？"]):
        f = font(15, True)
        tw = d.textlength(t, font=f)
        d.text((dx - tw / 2, dy - 20 + i * 24), t, font=f, fill=(201, 84, 26))
    line(d, [(730, 270), (dx - 76, 270)], BLUE_DEEP, 2, arrow=True)

    # 是 → 已通过
    box(d, dx - 100, 60, 200, 80, "已通过\nAPPROVED", WHITE, BLUE, font(16, True))
    line(d, [(dx, dy - 62), (dx, 140)], (201, 84, 26), 2, arrow=True)
    label(d, dx + 12, 175, "是", font(15, True), (201, 84, 26))

    # 已通过 → 归档
    box(d, 1010, 60, 190, 80, "已归档\nARCHIVED", WHITE, BLUE, font(16, True))
    line(d, [(dx + 100, 100), (1010, 100)], BLUE_DEEP, 2, arrow=True)
    label(d, 950, 80, "归档", font(13))

    # 否 → 已驳回
    box(d, dx - 100, 420, 200, 80, "已驳回\nREJECTED", WHITE, BLUE, font(16, True))
    line(d, [(dx, dy + 62), (dx, 420)], (201, 84, 26), 2, arrow=True)
    label(d, dx + 12, 380, "否（必填意见）", font(14), (201, 84, 26))

    # 驳回 → 重新发起（虚线）
    line(d, [(dx - 100, 460), (150, 460), (150, 310)], GREY, 2, dash=True, arrow=True)
    label(d, 300, 440, "学生补充材料后重新发起（生成新单据，历史保留）", font(13))

    # 约束说明
    d.rounded_rectangle([1000, 380, W - 40, 620], radius=14, fill=FILL, outline=BLUE, width=1)
    notes = ["状态机约束",
             "· 同一学生同时只能有 1 条在途单（DRAFT / PENDING）",
             "· 只有 DRAFT 可提交，只有 PENDING 可审核",
             "· 驳回必须填写审核意见",
             "· 审核带 version 乐观锁，后提交者返回 409",
             "· 通过后自动回写 student.status"]
    ty = 396
    for i, ln in enumerate(notes):
        d.text((1020, ty), ln, font=font(14, i == 0), fill=(BLUE_DEEP if i == 0 else INK))
        ty += 34

    p = os.path.join(OUT, "fig-2-1-flow.png")
    img.save(p, dpi=(200, 200))
    return p


# ==========================================================================
# ==========================================================================
# 图 4：系统架构图
# ==========================================================================
def fig_arch():
    W, H = 1560, 900
    img, d = canvas(W, H, "")

    # 四层
    layers = [
        ("表现层", 90, "Chrome / Edge 浏览器 · 单页应用（SPA）· 响应式布局"),
        ("前端层", 250, "Vue 3 + Vite + Element Plus　|　Pinia 状态管理 · Axios 请求拦截器 · 路由守卫"),
        ("后端层", 430, "Spring Boot 3.2.5　|　Controller → Service → Repository　|　JWT 过滤器 + Security 授权"),
        ("数据层", 620, "MySQL 8.0（edu_affairs 库，13 张表）　|　Hibernate 6.4 / Spring Data JPA"),
    ]
    for title, y, desc in layers:
        d.rounded_rectangle([60, y, 1500, y + 110], radius=16, fill=FILL, outline=BLUE, width=2)
        d.rounded_rectangle([60, y, 250, y + 110], radius=16, fill=FILL2, outline=BLUE, width=2)
        d.rectangle([235, y, 250, y + 110], fill=FILL2)
        f = font(19, True)
        tw = d.textlength(title, font=f)
        d.text((155 - tw / 2, y + 42), title, font=f, fill=BLUE_DEEP)
        f2 = font(16)
        for i, part in enumerate(desc.split("|")):
            d.text((280, y + 26 + i * 30), part.strip(), font=f2, fill=INK)

    # 层间箭头
    for y in (200, 360, 540):
        line(d, [(780, y + 24), (780, y + 52)], BLUE_DEEP, 3, arrow=True)
    label(d, 800, 224, "HTTP / JSON", font(14), INK2)
    label(d, 800, 384, "REST 调用（Bearer Token）", font(14), INK2)
    label(d, 800, 564, "JDBC / 连接池（HikariCP）", font(14), INK2)

    # 侧注：鉴权链路
    d.rounded_rectangle([1130, 300, 1500, 410], radius=14, fill=(255, 247, 240), outline=ORANGE, width=2)
    d.text((1148, 312), "鉴权链路", font=font(16, True), fill=(201, 84, 26))
    d.text((1148, 340), "登录 → 签发 JWT → 前端存储", font=font(14), fill=INK)
    d.text((1148, 364), "每次请求带 Authorization: Bearer", font=font(14), fill=INK)
    d.text((1148, 388), "@PreAuthorize 做接口级权限兜底", font=font(14), fill=INK)
    line(d, [(1130, 355), (1000, 490)], ORANGE, 2, dash=True, arrow=True)

    # 底部说明
    label(d, 60, 790, "说明：前后端分离部署。前端构建产物可作为静态资源由 Nginx 托管，也可由 Spring Boot 内置 Tomcat 直接托管（本项目演示采用后者，端口 8317）。",
          font(14), INK2)

    p = os.path.join(OUT, "fig-3-1-arch.png")
    img.save(p, dpi=(200, 200))
    return p


# ==========================================================================
# ==========================================================================
# 图 6：页面线框图（三栏：登录 / 驾驶舱 / 列表）
# ==========================================================================
def fig_wireframe():
    W, H = 1600, 760
    img, d = canvas(W, H, "")

    def panel(x, y, w, h, title):
        d.rounded_rectangle([x, y, x + w, y + h], radius=16, fill=WHITE, outline=BLUE, width=2)
        d.rounded_rectangle([x, y, x + w, y + 40], radius=16, fill=FILL2, outline=BLUE, width=2)
        d.rectangle([x, y + 28, x + w, y + 40], fill=FILL2)
        d.text((x + 16, y + 10), title, font=font(16, True), fill=BLUE_DEEP)

    def bar(x, y, w, h=12, color=(226, 236, 250)):
        d.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=color)

    # 登录页
    panel(40, 80, 470, 620, "登录页 /login")
    d.rounded_rectangle([60, 140, 300, 680 - 120], radius=12, fill=FILL, outline=BLUE, width=1)
    d.text((80, 160), "插画区", font=font(14), fill=INK2)
    d.text((80, 186), "（蔚蓝球状色块 + 星芒）", font=font(13), fill=GREY)
    d.rounded_rectangle([320, 140, 490, 560], radius=12, fill=WHITE, outline=GREY, width=1)
    d.text((336, 156), "登录卡片", font=font(14, True), fill=INK)
    bar(336, 190, 130, 10, (210, 224, 244))
    bar(336, 220, 138, 26, (238, 245, 253))
    bar(336, 258, 130, 10, (210, 224, 244))
    bar(336, 288, 138, 26, (238, 245, 253))
    bar(336, 330, 138, 30, (43, 107, 232))
    d.text((344, 336), "登 录", font=font(14, True), fill=WHITE)
    d.text((336, 376), "演示角色快捷入口", font=font(12), fill=INK2)

    # 驾驶舱
    panel(540, 80, 520, 620, "驾驶舱 /dashboard")
    bar(560, 140, 480, 60, (232, 242, 255))
    d.text((576, 156), "问候 + 今日概览（hero）", font=font(13), fill=INK2)
    for i in range(4):
        d.rounded_rectangle([560 + i * 120, 216, 560 + i * 120 + 108, 292], radius=10, fill=WHITE, outline=GREY, width=1)
        bar(572 + i * 120, 232, 40, 8)
        bar(572 + i * 120, 250, 56, 18, (43, 107, 232))
    for i in range(2):
        d.rounded_rectangle([560 + i * 240, 308, 560 + i * 240 + 228, 456], radius=10, fill=WHITE, outline=GREY, width=1)
        d.text((576 + i * 240, 320), "图表区（环形/条形）", font=font(12), fill=INK2)
        d.ellipse([600 + i * 240, 350, 700 + i * 240, 450], outline=(200, 218, 240), width=10)
    for i in range(2):
        d.rounded_rectangle([560 + i * 240, 472, 560 + i * 240 + 228, 620], radius=10, fill=WHITE, outline=GREY, width=1)
        d.text((576 + i * 240, 484), "图表区（柱状/折线）", font=font(12), fill=INK2)

    # 列表页
    panel(1090, 80, 470, 620, "学籍档案 /students")
    bar(1110, 136, 200, 30, (238, 245, 253))
    bar(1320, 136, 100, 30, (238, 245, 253))
    d.rounded_rectangle([1430, 136, 1500, 166], radius=8, fill=(43, 107, 232))
    d.text((1444, 142), "查询", font=font(12, True), fill=WHITE)
    d.rounded_rectangle([1110, 190, 1540, 220], radius=6, fill=FILL2)
    for i, t in enumerate(["学号", "姓名", "班级", "状态"]):
        d.text((1122 + i * 105, 196), t, font=font(12, True), fill=INK2)
    for r in range(6):
        y = 232 + r * 50
        d.line([1110, y, 1540, y], fill=(232, 240, 250), width=1)
        for c in range(4):
            bar(1122 + c * 105, y + 14, 66, 10, (228, 238, 250))
    bar(1110, 556, 90, 10, (210, 224, 244))
    d.rounded_rectangle([1420, 548, 1540, 578], radius=8, fill=WHITE, outline=GREY, width=1)
    d.text((1432, 554), "上一页 / 下一页", font=font(11), fill=INK2)

    p = os.path.join(OUT, "fig-6-1-wireframe.png")
    img.save(p, dpi=(200, 200))
    return p


if __name__ == "__main__":
    for fn in (fig_function, fig_usecase, fig_er, fig_arch, fig_flow, fig_wireframe):
        print("generated:", fn())

