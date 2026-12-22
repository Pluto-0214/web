# 云橙教务 · 学生教务管理系统（初版 Demo）

> 《Web 应用开发》课程项目 · 学籍学业治理方向
> Spring Boot 3.2.5 + Spring Security 6 + Spring Data JPA + MySQL 8 + 原生 HTML/CSS/JS

---

## 一、这是什么

一个可以直接跑起来的**学籍全生命周期管理**演示系统，覆盖需求说明书里的核心主线：

```
入学建档 → 学籍异动（休学/复学/转专业/退学）审批 → 学分进度 → 毕业资格审核 → 学业预警
```

已经实现并**实测通过**的功能：

| 模块 | 内容 | 状态 |
| --- | --- | --- |
| 登录鉴权 | JWT 签发/校验、BCrypt 密码、连续 5 次失败锁定 10 分钟 | ✅ |
| 权限控制 | 5 角色（系统管理员/院系教务/任课教师/辅导员/学生）+ 权限码 + `@PreAuthorize` 后端兜底 | ✅ |
| 学籍档案 | 分页、关键字/班级/学籍状态组合查询、增删改、外键保护 | ✅ |
| 学籍异动 | 完整状态机（草稿→待审→通过/驳回→归档）、乐观锁、审批回写学籍状态 | ✅ |
| 学分进度 | 绩点换算、GPA 加权、必修/选修学分达成度、课程成绩单 | ✅ |
| 毕业审核 | 按培养方案四条规则批量预审、结果落库、通过率统计 | ✅ |
| 学业预警 | 挂科≥2 门 / 学分落后≥10 两条规则生成，可标记处理 | ✅ |
| 驾驶舱 | 4 个 KPI + 5 组图表（状态占比、专业分布、成绩分布、异动趋势） | ✅ |
| 我的学籍 | 学生角色只能看自己的档案（数据级权限） | ✅ |

界面按你给的参考插画定调：大面积留白 + 蔚蓝渐变 + 橙红点缀 + 柠檬黄细线 + 贴纸质感，全部手写 CSS/SVG，**零外部依赖**（无 CDN、无框架、可离线打开）。

---

## 二、怎么跑起来

### 前置条件
- JDK 17 或以上（本机是 JDK 18）
- MySQL 8 已启动，账号 `TAN / TC20040214`
- Maven（用 IDEA 自带的即可）

### 第 1 步：建库导数据

```bash
# 在项目根目录执行（Windows 下用 cmd 的重定向，PowerShell 不支持 < ）
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uTAN -pTC20040214 --default-character-set=utf8mb4 < sql/01_schema.sql
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uTAN -pTC20040214 --default-character-set=utf8mb4 < sql/02_seed.sql
```

> 本机实际安装路径是 `E:\Program Files\MySQL\MySQL Server 8.0\bin\`，按自己的改。
> 脚本自带 `CREATE DATABASE IF NOT EXISTS edu_affairs` 和 `TRUNCATE`，**可以反复执行**，随时把数据恢复成初始 120 人。

### 第 2 步：启动后端

**方式 A（推荐，用 IDEA）**：打开 `pom.xml` 所在目录 → 等依赖下载完 → 运行 `com.yunorange.edu.EduAffairsApplication`。

**方式 B（命令行）**：

```bash
mvn spring-boot:run
```

**方式 C（本机离线兜底）**：外网被阻断时 Maven 拉不到新依赖，用已缓存的 classpath 直接起：

```powershell
# 1) 编译
& "D:\JavaClass\IntelliJ IDEA 2026.2.3\plugins\maven-plugin\lib\maven3\bin\mvn.cmd" -o -B -DskipTests compile
# 2) 启动（classpath.txt 由 Maven -X 日志生成，见 tools/build-classpath.ps1）
java -cp (Get-Content target\classpath.txt -Raw) com.yunorange.edu.EduAffairsApplication
```

### 第 3 步：打开浏览器

```
http://localhost:8317
```

（8080 常被其它工具占用，所以本项目固定用 8317，可在 `application.yml` 里改。）

### 演示账号

| 角色 | 账号 | 密码 | 数据范围 |
| --- | --- | --- | --- |
| 系统管理员 | `admin` | `123456` | 全校数据；用户管理、角色权限、系统设置 |
| 院系教务 | `affairs_cs` / `affairs_dm` / `affairs_jg` | `123456` | 各自学院：计算机与人工智能学院 / 数字媒体与创意设计学院 / 经济管理学院（各 40 人） |
| 任课教师 | `142800001` ~ `142800024` | `123456`（首次登录须改密） | 只管理本人任教课程的成绩 |
| 辅导员 | `142800025` ~ `142800036` | `123456`（首次登录须改密） | 只管理所带班级 |
| 学生 | `2023010101` 等全部学号 | `123456`（首次登录须改密） | 仅本人数据 |

> 全部 120 名学生均已按学号开户；初始密码均为 BCrypt 摘要存储的 `123456`，学生、任课教师、辅导员首次登录须改密。
> 原校级教务账号已取消，教务业务由各二级学院的院系教务账号按院系分别处理。

--- | --- | --- | --- |
| 系统管理员 | `admin` | `123456` | 全部模块 |
| 院系教务 | `affairs` | `123456` | 全部业务模块（审批 / 预审 / 预警） |
| 教师 | `teacher` | `123456` | 驾驶舱、学籍只读、预警查看 |
| 学生 | `2023010101` | `123456` | 驾驶舱 + 只能看自己的学籍 |

> 学生账号对应学号 `2023010101`～`2023010106`（前 6 名学生配了登录账号）。
> 密码在数据库里是 BCrypt 摘要，明文无法反查，这是需求文档「密码加密存储」的落地。

---

## 三、目录结构

```
edu-affairs/
├── pom.xml                             # 依赖与插件版本（离线仓库锁定了版本）
├── sql/
│   ├── 01_schema.sql                   # 13 张表，含外键、索引、字段注释
│   └── 02_seed.sql                     # 120 名学生 / 1200 条成绩 / 14 条异动
├── tools/
│   ├── gen_seed.py                     # 种子数据生成器（确定性，可重跑）
│   ├── PassGen.java                    # 生成 BCrypt 摘要的小工具
│   └── build-classpath.ps1             # 离线生成 target/classpath.txt
└── src/main/
    ├── java/com/yunorange/edu/
    │   ├── EduAffairsApplication.java  # 启动类
    │   ├── common/                     # 统一响应体、分页、业务异常、全局异常处理
    │   ├── config/                     # JWT 服务、认证过滤器、Security 配置
    │   ├── domain/                     # 13 个实体（= 13 张表）
    │   ├── repository/                 # Spring Data JPA 仓储
    │   ├── dto/                        # 前后端契约（record）
    │   ├── service/                    # 业务核心：状态机、学分、毕业、预警、统计
    │   └── web/                        # 控制器（只收参数 + 鉴权）
    └── resources/
        ├── application.yml             # 端口 8317、数据源、JWT 配置
        └── static/                     # 前端（零依赖）
            ├── index.html              # 骨架：登录页 + 应用外壳
            └── assets/
                ├── style.css           # 设计变量在文件顶部，改一处全站换色
                ├── api.js              # 统一请求封装（Bearer token / 三段式响应）
                ├── charts.js           # 手写 SVG 图表（环形/柱状/折线/横条/进度环）
                └── app.js              # hash 路由 + 各视图 + 弹窗 + 事件派发
```

---

## 四、代码怎么读（4 条主线）

### 1）请求怎么走

```
浏览器 app.js
  → api.js 带上 Authorization: Bearer <token>
  → JwtAuthFilter 验签，把「用户名 + ROLE_角色」放进 SecurityContext
  → SecurityConfig 的授权规则 + Controller 上的 @PreAuthorize
  → Service（业务规则）
  → Repository（JPA）
  → MySQL
  → ApiResponse{code,message,data} 原路返回
```

### 2）状态机在哪

`service/StatusChangeService.java`。四条边分别对应四个接口：

```
POST /api/status-changes              创建草稿 DRAFT
POST /api/status-changes/{id}/submit  DRAFT → PENDING
POST /api/status-changes/{id}/audit   PENDING → APPROVED / REJECTED（驳回必填意见）
POST /api/status-changes/{id}/archive APPROVED → ARCHIVED
```

三个业务规则：同一学生只能有一条在途单（409）、驳回必须写意见（400）、
审批带 `version` 乐观锁（409「已被其他院系教务处理」）。

### 3）学分/GPA 口径在哪

`service/CreditService.java`，**全系统只此一处**：

- 单科绩点：≥60 时 `(总评-50)/10`，否则 0
- GPA：`Σ(绩点×学分)/Σ学分`
- 已修学分只算及格课，同一门课多次考试取最高分

学生详情、毕业审核、预警、驾驶舱都用它算，所以数字永远对得上。

### 4）图表为什么是手写 SVG

前端 `src/utils/charts.js` 用 200 行手写 SVG 画了环形、柱状、折线、横条与进度环，
好处是零依赖、样式完全可控（配色与参考插画一致）。若要换成 ECharts，
只需替换这几个导出函数，调用方（视图组件）不用改。

---

## 五、接口一览（20 个）

| 方法 | 路径 | 说明 | 鉴权 |
| --- | --- | --- | --- |
| POST | `/api/auth/login` | 登录签发 JWT | 否 |
| GET | `/api/auth/me` | 当前用户 + 权限码 | 是 |
| GET | `/api/students/page` | 学籍分页 + 条件查询 | 是 |
| GET | `/api/students/{id}` | 学籍详情（含异动、学分） | 是 |
| GET | `/api/students/me` | 学生查本人档案 | 是 |
| POST | `/api/students` | 新增学籍 | 是 |
| PUT | `/api/students/{id}` | 修改学籍 | 是 |
| DELETE | `/api/students/{id}` | 删除（有成绩/异动则 409） | 是 |
| GET | `/api/status-changes/page` | 异动分页 | 是 |
| GET | `/api/status-changes/{id}` | 异动详情 | 是 |
| POST | `/api/status-changes` | 创建草稿 | 是 |
| POST | `/api/status-changes/{id}/submit` | 提交审批 | 是 |
| POST | `/api/status-changes/{id}/audit` | 审核 | 是 |
| POST | `/api/status-changes/{id}/archive` | 归档 | 是 |
| GET | `/api/credits/{studentId}` | 学分进度 | 是 |
| POST | `/api/graduation/audit/batch` | 批量预审 | 是 |
| GET | `/api/graduation/page` | 预审结果分页 | 是 |
| GET | `/api/warnings/page` | 预警分页 | 是 |
| POST | `/api/warnings/generate` | 生成预警 | 是 |
| GET | `/api/dashboard/summary` | 驾驶舱聚合 | 是 |

统一响应体：`{"code":200,"message":"ok","data":{...}}`；
分页 `data = {records,total,current,size}`；
错误码：400 参数/业务校验、401 未登录、403 越权、409 冲突、423 账号锁定。

---

## 六、5 分钟演示脚本（答辩照着走）

1. `admin` 登录 → 驾驶舱看 KPI 与 5 张图（说明数据口径来自后端）。
2. 学籍档案：搜「计科」班级 + 状态「休学」→ 演示**分页 + 条件查询**；点详情看**学分进度环 + 异动时间线**。
3. 异动审批：点「新建申请」→ 选学生、选休学、写原因 → **保存草稿** → 列表里点「提交」→ 状态变「待审核」。
4. 点「审核」→ 先留空意见选驳回 → **弹出 400「驳回时必须填写审核意见」**（异常分支演示）→ 再填意见通过 → **学生详情里学籍状态自动变「休学」**（回写演示）。
5. 毕业审核：选「计算机科学与技术 + 2023 级」→ 批量预审 → 看通过/未通过人数与原因明细。
6. 学业预警：选学期 → 重新生成 → 看两类预警。
7. 换 `2023010101` 登录 → 只能看到「我的学籍」，手动改 URL 访问 `/api/students/page` → **403**（越权演示）。

---

## 七、已知限制与下一步

| 项 | 现状 | 下一步 |
| --- | --- | --- |
| 接口文档 | ✅ 已接入 Knife4j 4.5，访问 `/doc.html` 可在线调试 | — |
| 前端框架 | ✅ 已迁移 Vue 3.5 + Vite 5.4 + Element Plus 2.14 + Pinia 2.3 + Axios 1.21 | — |
| 图表 | 手写 SVG（无额外依赖，离线可用） | 需要更丰富的图表时再换 ECharts，接口已按图表维度组织好 |
| 打包 | `mvn package` 需联网下载 boot 插件依赖 | 网络可用后 `mvn clean package` 打成 jar 直接 `java -jar` |
| 密码 | 演示账号统一 123456 | 上线前强制改密 + 加图形验证码 |

---

## 八、常见问题

- **端口占用**：`application.yml` 里 `server.port` 改成 8318 等端口即可。
- **中文乱码**：导入 SQL 必须带 `--default-character-set=utf8mb4`；JDBC URL 已带 `characterEncoding=utf8`。
- **登录提示锁定**：连续输错 5 次会锁 10 分钟，直接改库 `UPDATE sys_user SET fail_count=0, lock_until=NULL;` 即可。
- **想清空重来**：重跑 `sql/01_schema.sql`（会 DROP 表）+ `sql/02_seed.sql`。
- **毕业审核结果是空的**：初始数据已预跑过 2023 级的预审（40 通过 / 20 未通过，通过率 66.7%）。
  如果重跑了 `02_seed.sql`，页面点一次「批量预审」即可恢复。

---

## 九、版本管理与提交记录

课程要求「设计过程中有 GIT 的提交记录」，本项目按功能拆分提交，规范见
[docs/Git提交规范.md](docs/Git提交规范.md)。

```bash
git log --oneline --graph --date=short     # 查看开发过程
git show <hash> --stat                     # 看某次提交改了哪些文件
```

- 提交信息格式：`type(scope): 中文摘要`（feat / fix / docs / chore / build …）；
- 每次提交对应一个可独立说明的功能点，scope 与需求编号（AUTH/STU/CHG/GRD…）对应；
- 里程碑标签：`v0.1.0-demo`（当前可运行原型）；
- `docs/提交记录.md`：自动导出的提交清单，可直接贴进设计报告附录。

重新导出提交记录：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools\export-git-log.ps1
```


---

## 十、前端工程（Vue 3）

原型阶段的前端是原生 HTML/CSS/JS，现已迁移为 **Vue 3 + Vite + Element Plus + Pinia + Axios**，
源码在 `frontend/`，构建产物输出到 `src/main/resources/static/`，由 Spring Boot 直接托管。

```bash
cd frontend
npm install          # 首次
npm run dev          # 开发：http://localhost:5173（/api 代理到 8317）
npm run build        # 构建：产物写入 ../src/main/resources/static
```

目录结构：

```
frontend/src/
├── main.js            入口：注册 Pinia、Router、Element Plus（中文包）
├── App.vue
├── router/index.js    路由表 + 全局守卫（未登录跳登录、无权限跳 403 页）
├── stores/user.js     Pinia：令牌、用户信息、权限判断
├── api/
│   ├── http.js        Axios 实例：拦截器统一带令牌、统一解析 code
│   └── index.js       按模块拆分的接口函数
├── layouts/MainLayout.vue   侧边导航 + 顶栏 + 内容区
├── views/             9 个页面（登录、驾驶舱、学籍、异动、毕业、预警、我的学籍、关于、403）
├── components/StudentDetailPanel.vue   档案 + 学分环 + 成绩单 + 异动时间线
└── utils/             图表（SVG）与格式化工具
```

接口文档：启动后访问 **http://localhost:8317/doc.html**（Knife4j，7 个分组 / 21 个接口，可在线填参调试）。

---

## 常见问题：启动后端提示 `Port 8317 was already in use`

说明已经有一个后端实例（或别的程序）在占用 8317 端口，并不是代码错误。处理方式：

1. 如果 IDEA 里已经有一个运行中的 `EduAffairsApplication`，先点 Stop 停掉；
2. 或者找到占用端口的进程并结束（Windows 命令提示符）：

```bat
netstat -ano | findstr :8317
taskkill /PID <上一步最后一列显示的 PID> /F
```

3. 再重新运行；如还想换端口，可在 Run Configuration 的 Program arguments 里加 `--server.port=8318`。

本项目后端验证：`java -cp target/classes;依赖 com.yunorange.edu.EduAffairsApplication` 正常启动约 6 秒，`http://localhost:8317/doc.html` 可访问接口文档。
