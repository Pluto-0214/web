# -*- coding: utf-8 -*-
"""生成两份《个人工作说明》：谭程（后端/数据库/文档）、司宾凯（前端/导出）。
内容基于真实的提交记录、代码量与踩坑记录。"""
import docx
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

BLUE = RGBColor(0x1B, 0x4F, 0x9C)
GREY = RGBColor(0x6B, 0x7C, 0x93)


def new_doc():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.0)
    return doc


def set_font(run, size=10.5, bold=False, name="宋体", color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Times New Roman"
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)


def title(doc, text, sub):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(text), 18, True, "黑体", BLUE)
    p.paragraph_format.space_after = Pt(6)
    q = doc.add_paragraph()
    q.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(q.add_run(sub), 10.5, False, "宋体", GREY)
    q.paragraph_format.space_after = Pt(16)


def h(doc, text):
    p = doc.add_paragraph()
    set_font(p.add_run(text), 13, True, "黑体", BLUE)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)


def body(doc, text, indent=True):
    p = doc.add_paragraph()
    set_font(p.add_run(text), 10.5)
    p.paragraph_format.first_line_indent = Pt(21) if indent else Pt(0)
    p.paragraph_format.line_spacing = 1.45
    p.paragraph_format.space_after = Pt(5)


def bullet(doc, text):
    p = doc.add_paragraph()
    set_font(p.add_run("· " + text), 10.5)
    p.paragraph_format.left_indent = Pt(20)
    p.paragraph_format.line_spacing = 1.4
    p.paragraph_format.space_after = Pt(2)


def table(doc, headers, rows, widths, size=8.5):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, hd in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run(hd), size, True)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            set_font(p.add_run(str(val)), size)
    for r in t.rows:
        for i, w in enumerate(widths):
            r.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


# ============================================================
# 文档一：谭程
# ============================================================
def build_tan():
    d = new_doc()
    title(d, "云橙教务 · 个人工作说明", "第 4 组 ｜ 谭程（组长） ｜ 后端业务 · 数据库 · 文档 ｜ 2026 年 12 月")

    h(d, "一、我负责的范围")
    body(d, "在本项目中我担任组长，负责总体设计、数据库建模、后端业务实现与全部课程文档，"
            "并在最后阶段负责构建、验收与交付打包。个人提交 46 次，涉及 252 个文件的变更；"
            "项目最终代码量为后端 57 个 Java 文件 2752 行、前端 21 个文件 2021 行。")
    table(d,
          ["模块", "我做的具体内容", "对应产物"],
          [
              ["数据库设计", "13 张业务表、外键与索引、命名与注释规范；演示数据 120 名学生、1200 条成绩、14 条异动、19 条预警、9 个账号",
               "sql/01_schema.sql、sql/02_seed.sql"],
              ["后端骨架", "13 个 JPA 实体、12 个仓储接口、集中式 DTO、统一响应体 / 分页结构 / 全局异常处理",
               "domain/、repository/、dto/、common/"],
              ["鉴权与权限", "JWT 签发与校验、Spring Security 过滤器链、基于「角色—权限码」的接口级授权、登录失败锁定",
               "config/、service/AuthService、PermissionService"],
              ["学籍管理", "分页与条件查询（JPA Specification）、详情聚合（档案+成绩+异动）、增删改、删除前引用检查",
               "service/StudentService、web/StudentController"],
              ["学分与绩点", "统一学分与 GPA 计算口径，供详情、驾驶舱、毕业审核共用",
               "service/CreditService"],
              ["异动审批", "DRAFT→PENDING→APPROVED/REJECTED→ARCHIVED 状态机，乐观锁防并发，审核通过回写学籍",
               "service/StatusChangeService"],
              ["毕业预审", "培养方案驱动的四条判定规则，批量预审 60 人并按专业年级记录结果",
               "service/GraduationService"],
              ["学业预警", "按学分/GPA 规则生成预警、预警处理与统计",
               "service/WarningService"],
              ["驾驶舱", "KPI 与学生分布、GPA 分布、历届人数、预警趋势的聚合查询",
               "service/DashboardService"],
              ["文档与答辩", "需求说明书、分析设计报告、代码导览、讲解提纲、提交记录导出",
               "交付文档/、docs/"],
              ["构建与交付", "依赖与版本锁定、打包脚本、全链路自测、交付包整理",
               "pom.xml、tools/、交付 zip"],
          ],
          [3.0, 9.4, 4.4])

    h(d, "二、我是怎么做的")
    body(d, "① 先定模型，再写代码。", indent=False)
    body(d, "动手写接口之前先把 E-R 图和数据字典定下来：学生、班级、专业、院系是一条链，"
            "成绩、异动、审核、预警都挂在学生上。表结构稳定后，实体和查询几乎不用返工。")
    body(d, "② 严格分层，业务规则只放在 Service。", indent=False)
    body(d, "Controller 只做三件事——收参数、@PreAuthorize 鉴权、调 Service 后包 ApiResponse；"
            "学分口径、毕业规则、状态流转全部集中在 Service，避免同一个规则在多个页面出现不同答案。")
    body(d, "③ 用状态机 + 乐观锁处理审批。", indent=False)
    body(d, "异动记录带 version 字段，前端提交时把 version 一起带回；两人同时审核时，"
            "后提交的一方收到 409「数据已被他人修改，请刷新后重试」，而不是把前一个人的结果覆盖掉。")
    body(d, "④ 事务边界逐个确认。", indent=False)
    body(d, "登录失败计数必须独立事务（REQUIRES_NEW），否则后续抛出的「密码错误」异常会把计数一起回滚，"
            "锁定规则永远不生效——这是实测发现并修掉的问题。")
    body(d, "⑤ 每个模块做完就自测，并同步文档。", indent=False)
    body(d, "用 PowerShell 脚本逐条打接口（登录、分页、详情、状态流转、越权、导出），"
            "确认返回码与数据对得上；同时把设计报告里对应的「完成情况」「接口清单」更新掉，"
            "保证交给老师的文档和代码说的是同一件事。")

    h(d, "三、我怎样和 AI 配合")
    body(d, "先说明实际情况：这个项目的体量（近 5000 行代码、13 张表、28 个接口、4 份文档、6 张设计图）"
            "远超我们两个人的手写能力，AI 编码助手是主要的生产工具。我的定位是「需求方 + 验收方」，"
            "AI 是「实现方」，所有产出必须由我跑通、核对后才算完成。")
    body(d, "具体用法：", indent=False)
    bullet(d, "需求与表结构：我先用文字写清字段、约束和业务规则，让 AI 生成建表语句与种子数据脚本，"
              "我再逐字段核对类型、外键与示例数据是否合理。")
    bullet(d, "代码骨架：实体、仓储、Controller、DTO 这类样板代码由 AI 生成初版，业务规则（学分怎么算、"
              "毕业四条规则、谁能审什么）由我确定并写进 Service。")
    bullet(d, "排错：把报错日志和复现步骤贴给 AI，让它给几个可能原因，我再逐个复现验证——"
              "本项目三个关键缺陷都是这样定位的。")
    bullet(d, "文档与图：AI 负责 Word 排版、生成 6 张设计插图、导出 PDF；内容与数据由我核对，"
              "避免出现「文档说做了、代码里没有」的情况。")
    bullet(d, "测试：AI 生成接口自测脚本，我执行并看结果，把每一条通过/失败都记录下来。")
    body(d, "我坚持做的把关：", indent=False)
    bullet(d, "业务口径：学分绩点公式、毕业四条判定、预警触发条件都必须和需求说明书一致；")
    bullet(d, "权限矩阵：哪个角色能调哪个接口，逐条写进 PermissionService 并用越权用例验证；")
    bullet(d, "错误码语义：409 表示冲突、423 表示锁定、403 表示越权，前端提示语要和后端含义对应；")
    bullet(d, "文档一致性：页面数、接口数、功能条数、完成情况，每次改动后重新核对一遍。")
    body(d, "AI 的边界也很明显：它不了解课程验收标准，有时会给出并不存在的字段或「看起来能跑」的代码，"
            "所以我给自己定的规矩是——任何功能必须真跑通、能截图、能复述，才算做完。")

    h(d, "四、踩过的坑")
    table(d,
          ["现象", "定位与解决"],
          [
              ["连续输错密码但账号从不锁定", "异常回滚把失败计数一起回滚了；把计数写入抽成 REQUIRES_NEW 独立事务后，验证 4/3/2/1 次后正确返回 423"],
              ["删除有成绩的学生返回 500", "外键约束异常被全局兜底成 500；改为删除前显式统计成绩/异动/审核/预警条数，返回 409 并提示改为「退学」"],
              ["接口文档 /doc.html 打不开", "SPA 的通配资源处理器把 Knife4j 的静态页一起接管了；改为只对已知前端路由做转发，文档恢复正常"],
              ["后端刚启动时首个请求偶发 500", "服务尚未完成初始化；演示时等日志出现 Started 再操作，已作为已知限制记录"],
          ],
          [5.2, 11.6])

    h(d, "五、不足与后续改进")
    body(d, "① 修改密码、成绩录入与发布、基础数据维护、操作日志查询四项（中/低优先级）未实现，"
            "已在设计报告 9.1 中如实写明；② 缺少单元测试与接口自动化测试，目前靠手工脚本验收；"
            "③ 权限仍是「角色—权限码」的常量映射，尚未做成可配置的用户-角色-权限三表模型。")

    h(d, "六、产出清单")
    table(d,
          ["类型", "内容", "位置"],
          [
              ["数据库", "建表脚本、种子数据脚本", "sql/"],
              ["后端", "57 个 Java 文件（实体、仓储、服务、控制器、通用层、配置）", "src/main/java/"],
              ["文档", "需求说明书、分析设计报告（docx+pdf）、关于代码导览、讲解提纲", "交付文档/、docs/"],
              ["脚本", "种子数据生成、设计图绘制、文档生成、提交记录导出", "tools/"],
          ],
          [2.6, 10.0, 4.2])

    d.save(r"D:\JavaClass\Final_Project\交付文档\个人工作说明_谭程.docx")
    print("已生成：个人工作说明_谭程.docx")


# ============================================================
# 文档二：司宾凯
# ============================================================
def build_si():
    d = new_doc()
    title(d, "云橙教务 · 个人工作说明", "第 4 组 ｜ 司宾凯 ｜ 前端页面 · 视觉规范 · 报表导出 ｜ 2026 年 12 月")

    h(d, "一、我负责的范围")
    body(d, "在本项目中我负责前端页面与视觉规范，以及报表导出模块。个人提交 8 次，涉及 99 个文件的变更，"
            "主要工作集中在前端 21 个文件（2021 行）与导出相关的后端实现上。")
    table(d,
          ["模块", "我做的具体内容", "对应产物"],
          [
              ["视觉规范", "配色变量（蔚蓝 / 橙红 / 青 / 柠檬）、圆角与阴影、卡片与表格样式；纯 CSS 绘制的插画（色块、云朵、星芒）",
               "frontend/src/styles/theme.css"],
              ["登录页", "左右分栏布局、表单校验、登录后按 redirect 跳转、令牌写入 Pinia 与本地存储",
               "views/LoginView.vue"],
              ["主框架", "侧边导航（按权限码动态生成）、顶栏问候与日期、当前用户信息与退出",
               "layouts/MainLayout.vue"],
              ["学籍列表页", "关键字/班级/学籍状态筛选、分页、新增与编辑弹窗、删除二次确认、详情抽屉（档案+学分+成绩+异动时间线）",
               "views/StudentsView.vue、components/StudentDetailPanel.vue"],
              ["驾驶舱图表", "四个手写 SVG 图表函数（环形占比、柱状、折线、横向条形）与学分进度环",
               "views/DashboardView.vue、utils/charts.js"],
              ["用户管理", "账号分页、角色下拉、启停用开关、重置密码、解除锁定",
               "views/UsersView.vue"],
              ["报表导出", "后端用 Apache POI 生成 .xlsx（表头样式、冻结首行、列宽自适应），前端以 blob 下载并解析中文文件名",
               "service/ExcelExportService、web/ExportController、utils/download.js"],
          ],
          [2.8, 9.6, 4.4])

    h(d, "二、我是怎么做的")
    body(d, "① 先做登录页当「样板」，再复制到其他页。", indent=False)
    body(d, "登录页把所有视觉元素（颜色、圆角、阴影、按钮、输入框）都定下来，抽成 CSS 变量；"
            "后面 8 个页面直接用这套变量，风格自然统一，也省去反复调样式的时间。")
    body(d, "② 用布局组件承载公共结构。", indent=False)
    body(d, "侧边栏、顶栏、内容区做成 MainLayout，路由的子页面只写自己的内容；"
            "菜单不是写死的，而是按当前用户的权限码过滤后渲染，学生登录自然只看到两项。")
    body(d, "③ 权限控制做两层：路由守卫 + 按钮显隐。", indent=False)
    body(d, "没登录访问任何页面会被守卫弹回登录页；没有对应权限码的按钮（新增、编辑、删除、导出）直接不渲染，"
            "避免出现「点了才报 403」的体验。")
    body(d, "④ 图表不用 ECharts，手写 SVG。", indent=False)
    body(d, "需求只要四种简单图形，引入图表库反而增加体积和样式适配成本。我用 200 行写了环形、柱状、折线、"
            "横条四个函数，输入是接口返回的数组，输出是 SVG 字符串，配色直接取主题变量。")
    body(d, "⑤ 导出做成「接口即筛选条件」。", indent=False)
    body(d, "前端把当前筛选条件原样传给后端，后端按同一套查询取出全部记录（不是当前页）生成文件；"
            "文件名用 RFC 5987 的 filename*=UTF-8'' 写法传中文，避免下载后乱码。")

    h(d, "三、我怎样和 AI 配合")
    body(d, "坦白说，以我目前的水平独立完成这些页面是不现实的：Element Plus 的表格、弹窗、时间线，"
            "以及 SVG 的坐标和路径计算，我都是在 AI 编码助手的帮助下完成的。我的角色是「提需求、调效果、验结果」。")
    body(d, "具体用法：", indent=False)
    bullet(d, "页面骨架：我先描述这一页要有哪些区块、交互是什么，AI 给出 Vue 单文件组件的初版，"
              "我再调间距、颜色、文案和交互细节。")
    bullet(d, "图表：我说明要什么图形、用哪几个颜色、数据从哪个字段来，AI 写出 SVG 的坐标计算，"
              "我再按实际数据调比例，保证不同数值下不变形。")
    bullet(d, "导出：AI 给出 POI 的写法与下载的 blob 处理，我负责核对列顺序、字段是否为空、中文文件名是否乱码。")
    bullet(d, "样式问题：把截图发给 AI，说明哪里丑、哪里挤，让它给 CSS 方案，我改完再截图对比。")
    body(d, "我坚持做的把关：", indent=False)
    bullet(d, "视觉一致性：9 个页面逐页截图对比，颜色、圆角、间距不能一页一个样；")
    bullet(d, "交互完整：新增/编辑/删除/导出/切页都要真的点一遍，不能只看代码；")
    bullet(d, "空状态与错误提示：没有数据时显示什么、请求失败时提示什么，都要有明确文案。")
    body(d, "AI 的局限我也踩到过：它给的代码经常「看起来对、跑起来错」，"
            "比如菜单渲染拿到的是路由记录对象而不是路径，页面直接白屏。所以我的原则是——"
            "AI 写的每一屏，我必须在浏览器里点通、截图确认，才算完成。")

    h(d, "四、踩过的坑")
    table(d,
          ["现象", "定位与解决"],
          [
              ["登录后驾驶舱白屏，侧边菜单空白", "菜单项是用路由子记录去 resolve 的，拿到的是对象不是路径；改用 router.getRoutes() 过滤并按固定顺序排序后正常"],
              ["导出的 Excel 文件名乱码", "响应头里中文需要 RFC 5987 的 filename*=UTF-8'' 编码；前端再从 Content-Disposition 解析并 decodeURIComponent"],
              ["登录页底部英文小注压在蓝色块上看不清", "原来是浅蓝色文字，改为白色加淡蓝描边，两种背景都可读"],
              ["刷新 /students 等地址返回 404", "history 模式需要服务端回退，配合谭程在后端加了只针对已知路由的转发"],
          ],
          [5.2, 11.6])

    h(d, "五、不足与后续改进")
    body(d, "① 页面只按桌面端设计，手机端未做响应式适配；② 图表是静态的，没有悬浮提示与点击钻取；"
            "③ 表单校验偏薄，主要依赖后端返回的错误提示；④ 前端没有组件级测试，回归靠人工点页面。")

    h(d, "六、产出清单")
    table(d,
          ["类型", "内容", "位置"],
          [
              ["页面", "9 个视图页面（登录、驾驶舱、学籍、异动、毕业、预警、用户、我的学籍、403）", "frontend/src/views/"],
              ["组件与布局", "主框架布局、学籍详情抽屉", "frontend/src/layouts/、components/"],
              ["样式与工具", "主题变量与全局样式、SVG 图表、下载与格式化工具", "frontend/src/styles/、utils/"],
              ["导出模块", "POI 生成 xlsx、下载接口、前端下载处理", "service/ExcelExportService、web/ExportController"],
          ],
          [2.8, 10.0, 4.2])

    d.save(r"D:\JavaClass\Final_Project\交付文档\个人工作说明_司宾凯.docx")
    print("已生成：个人工作说明_司宾凯.docx")


build_tan()
build_si()
