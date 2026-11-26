/* =========================================================================
   app.js —— 前端主逻辑（无框架、无构建）
   结构：
     1. 图标与工具函数
     2. 全局状态
     3. 登录 / 登出 / 进入应用
     4. 路由与导航
     5. 五个业务视图 + 关于页
     6. 弹窗与表单
     7. 事件委托：所有按钮通过 data-act 派发
   ========================================================================= */

/* ============================ 1. 图标与工具 ============================ */

const ICONS = {
    grid: '<rect x="3" y="3" width="7.5" height="7.5" rx="2"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="2"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="2"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="2"/>',
    users: '<circle cx="9" cy="8" r="3.4"/><path d="M2.8 20c0-3.4 2.8-5.6 6.2-5.6s6.2 2.2 6.2 5.6"/><path d="M16.5 5.4a3.2 3.2 0 0 1 0 6.2"/><path d="M18 20c0-2.6-1-4.4-2.6-5.2"/>',
    swap: '<path d="M4 8h13l-3-3"/><path d="M20 16H7l3 3"/>',
    cap: '<path d="M2.5 9.2 12 5l9.5 4.2L12 13.4 2.5 9.2Z"/><path d="M6.5 11.4v4.3c0 1.6 2.5 2.9 5.5 2.9s5.5-1.3 5.5-2.9v-4.3"/><path d="M21 9.6v5"/>',
    bell: '<path d="M18 16H6l1.6-2.2V9.6a4.4 4.4 0 0 1 8.8 0v4.2L18 16Z"/><path d="M10 19a2 2 0 0 0 4 0"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 10.6v6"/><circle cx="12" cy="7.6" r="1" fill="currentColor" stroke="none"/>',
    person: '<circle cx="12" cy="8" r="3.6"/><path d="M5 20c0-3.6 3.1-6 7-6s7 2.4 7 6"/>'
};

function icon(name, size) {
    const s = size || 18;
    return '<svg viewBox="0 0 24 24" width="' + s + '" height="' + s + '" fill="none" stroke="currentColor" ' +
        'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' + (ICONS[name] || '') + '</svg>';
}

function esc(s) {
    return String(s === null || s === undefined ? '' : s)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function n(v) { return v === null || v === undefined ? '—' : v; }

/** 学籍状态 → 颜色类 */
const ST_STATUS = { '在读': 'st-read', '休学': 'st-leave', '转专业': 'st-transfer', '退学': 'st-quit', '毕业': 'st-grad' };

/** 异动状态 → [中文, 标签样式] */
const CH_STATUS = {
    DRAFT: ['草稿', 'tag-gray'],
    PENDING: ['待审核', 'tag-orange'],
    APPROVED: ['已通过', 'tag-mint'],
    REJECTED: ['已驳回', 'tag-pink'],
    ARCHIVED: ['已归档', 'tag-blue']
};

function statusChip(status) {
    return '<span class="st ' + (ST_STATUS[status] || 'st-read') + '">' + esc(status) + '</span>';
}

function chChip(status) {
    const c = CH_STATUS[status] || [status, 'tag-gray'];
    return '<span class="tag ' + c[1] + '">' + c[0] + '</span>';
}

function greeting() {
    const h = new Date().getHours();
    if (h < 6) return '夜深了';
    if (h < 11) return '早上好';
    if (h < 14) return '中午好';
    if (h < 18) return '下午好';
    return '晚上好';
}

function todayText() {
    const d = new Date();
    const week = ['日', '一', '二', '三', '四', '五', '六'][d.getDay()];
    const m = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return d.getFullYear() + '-' + m + '-' + day + ' 星期' + week;
}

/* ============================ 2. 全局状态 ============================ */

const STATE = {
    meta: null,
    students: { page: 1, size: 10, keyword: '', classId: '', status: '', total: 0 },
    changes: { page: 1, size: 10, status: '', type: '', total: 0 },
    grad: { page: 1, size: 10, result: '', total: 0 },
    warns: { page: 1, size: 10, status: '', type: '', total: 0 },
    college: { majorId: 1, grade: 2023 }
};

/* ============================ 3. 登录 / 登出 ============================ */

function showLogin() {
    document.getElementById('login-screen').hidden = false;
    document.getElementById('app-shell').hidden = true;
    document.getElementById('login-error').classList.remove('show');
}

async function doLogin(username, password) {
    const btn = document.getElementById('login-btn');
    const err = document.getElementById('login-error');
    err.classList.remove('show');
    btn.disabled = true;
    btn.textContent = '正在验证…';
    try {
        await API.login(username, password);
        await enterApp();
    } catch (e) {
        err.textContent = e.message;
        err.classList.add('show');
    } finally {
        btn.disabled = false;
        btn.textContent = '进入系统';
    }
}

async function enterApp() {
    let user = API.me();
    if (!user) {
        user = await API.get('/api/auth/me');
        API.setUser(user);
    }
    document.getElementById('login-screen').hidden = true;
    document.getElementById('app-shell').hidden = false;

    document.getElementById('who-name').textContent = user.realName;
    document.getElementById('who-role').textContent = user.roleName;
    document.getElementById('who-avatar').textContent = (user.realName || '?').slice(0, 1);
    document.getElementById('role-tag').textContent = user.roleName;
    document.getElementById('today-tag').textContent = todayText();

    renderNav();
    await ensureMeta();
    if (!location.hash) location.hash = '#/dashboard';
    await route();
}

function logout() {
    API.logout();
    showLogin();
    location.hash = '';
    toast('已退出登录');
}

/* ============================ 4. 路由与导航 ============================ */

const ROUTES = [
    { key: 'dashboard', title: '驾驶舱', sub: '学籍、成绩与毕业审核的总览视图', icon: 'grid', perm: 'dashboard:view' },
    { key: 'students', title: '学籍档案', sub: '按学号、班级、学籍状态检索，支持新增与编辑', icon: 'users', perm: 'student:view' },
    { key: 'changes', title: '异动审批', sub: '休学 / 复学 / 转专业 / 退学，走「提交—审核—归档」状态机', icon: 'swap', perm: 'change:view' },
    { key: 'graduation', title: '毕业审核', sub: '按培养方案批量预审，输出通过率与未通过原因', icon: 'cap', perm: 'graduation:audit' },
    { key: 'warnings', title: '学业预警', sub: '成绩预警与学分预警，可一键重新生成', icon: 'bell', perm: 'warning:view' },
    { key: 'mine', title: '我的学籍', sub: '只能看到自己的档案（数据级权限）', icon: 'person', perm: 'student:self' },
    { key: 'about', title: '关于 / 代码导览', sub: '模块划分、接口清单与小组分工', icon: 'info', perm: null }
];

let state = API.me();

/** 是否具备教务类权限（用于前端按钮显隐，后端仍有 @PreAuthorize 兜底） */
function isAffairs() {
    const u = API.me();
    return !!u && (u.roleCode === 'ADMIN' || u.roleCode === 'AFFAIRS');
}

function renderNav() {
    const nav = document.getElementById('nav');
    nav.innerHTML = ROUTES.filter(function (r) {
        return !r.perm || API.has(r.perm);
    }).map(function (r) {
        return '<div class="nav-item" data-route="' + r.key + '">' + icon(r.icon) + '<span>' + r.title + '</span></div>';
    }).join('');
    nav.querySelectorAll('.nav-item').forEach(function (el) {
        el.addEventListener('click', function () {
            location.hash = '#/' + el.dataset.route;
        });
    });
}

async function ensureMeta() {
    if (!STATE.meta) {
        STATE.meta = await API.get('/api/meta');
    }
    return STATE.meta;
}

function currentRoute() {
    const key = (location.hash || '#/dashboard').replace('#/', '');
    return ROUTES.find(function (r) { return r.key === key; }) || ROUTES[0];
}

async function route() {
    const r = currentRoute();
    const view = document.getElementById('view');

    document.getElementById('page-title').textContent = r.title;
    document.getElementById('page-sub').textContent = r.sub;
    document.querySelectorAll('.nav-item').forEach(function (el) {
        el.classList.toggle('active', el.dataset.route === r.key);
    });

    if (r.perm && !API.has(r.perm)) {
        view.innerHTML = '<div class="card" style="padding:48px;text-align:center">' +
            '<span class="sparkle orange" style="position:static;display:inline-block;margin-bottom:12px"></span>' +
            '<div style="font-size:15px;font-weight:700;margin-bottom:8px">当前角色没有这个模块的权限</div>' +
            '<div class="tiny">后端已用 @PreAuthorize 拦截，直接调接口也会返回 403 —— 这正是「防越权」的演示点。</div></div>';
        return;
    }

    view.innerHTML = '<div class="card" style="padding:40px;text-align:center;color:var(--ink-3)">加载中…</div>';
    try {
        const html = await RENDERERS[r.key]();
        view.innerHTML = html;
        if (BINDERS[r.key]) BINDERS[r.key]();
    } catch (e) {
        view.innerHTML = '<div class="card" style="padding:40px;text-align:center">' +
            '<div style="font-size:15px;font-weight:700;color:#d8412f;margin-bottom:8px">数据加载失败</div>' +
            '<div class="tiny">' + esc(e.message) + '</div></div>';
    }
}

/* ============================ 5. 视图 ============================ */

/* ---------- 5.1 驾驶舱 ---------- */
async function viewDashboard() {
    const d = await API.get('/api/dashboard/summary');
    const user = API.me();

    const legend = d.statusDistribution.map(function (s, i) {
        return '<span><i style="background:' + Charts.colors[i % Charts.colors.length] + '"></i>' + esc(s.name) + ' · ' + s.value + '</span>';
    }).join('');

    return '' +
        '<section class="hero">' +
        '<div class="blob blob-a halftone"></div><div class="blob blob-b"></div>' +
        '<div class="sparkle orange" style="right:26%;top:20%"></div>' +
        '<div class="sparkle" style="right:18%;bottom:24%;width:10px;height:10px"></div>' +
        '<div class="hero-inner">' +
        '  <div>' +
        '    <h2>' + greeting() + '，' + esc(user.realName) + '</h2>' +
        '    <p>当前有 <b>' + d.pendingChanges + '</b> 条学籍异动等待审核、<b>' + d.warningOpen + '</b> 条学业预警未处理。' +
        '       学分与毕业审核的判定口径统一由后端计算，保证驾驶舱与学生详情页的数字一致。</p>' +
        '  </div>' +
        '  <div class="hero-badge"><strong>' + esc(todayText()) + '</strong><span>Academic Affairs · Route 03</span></div>' +
        '</div></section>' +

        '<div class="kpi-grid">' +
        kpi('在籍学生', d.studentTotal, '人', '在读 ' + d.inSchool + ' 人', '', 'blue') +
        kpi('待审异动', d.pendingChanges, '条', '休学 ' + d.suspended + ' · 转专业 ' + d.transferred, 'orange', 'orange') +
        kpi('未处理预警', d.warningOpen, '条', '成绩 / 学分两类规则', '', 'mint') +
        kpi('毕业审核通过率', d.graduationPassRate, '%', '已审 ' + (d.graduationPass + d.graduationFail) + ' 人', '', 'lime') +
        '</div>' +

        '<div class="grid-2">' +
        panel('学籍状态分布', 'Status Mix', '<div class="chart-wrap">' + Charts.donut(d.statusDistribution) + '</div>' +
            '<div class="legend">' + legend + '</div>') +
        panel('各专业在籍人数', 'By Major', '<div class="chart-wrap">' + Charts.hbars(d.majorDistribution) + '</div>') +
        '</div>' +

        '<div class="grid-2">' +
        panel('成绩分布', 'Score Bands', '<div class="chart-wrap">' + Charts.vbars(d.scoreDistribution) + '</div>') +
        panel('学籍异动趋势', 'Change Trend', d.changeTrend.length
            ? '<div class="chart-wrap">' + Charts.line(d.changeTrend) + '</div>'
            : '<div class="empty">暂无异动记录</div>') +
        '</div>' +

        '<div class="card panel">' +
        '<div class="panel-head"><h3>本期要点</h3><span class="script">Watch List</span></div>' +
        '<div class="info-grid">' +
        infoItem('平均绩点', d.avgGpa.toFixed(2) + ' / 4.0', '全校加权口径：Σ(绩点×学分)/Σ学分') +
        infoItem('毕业审核通过', d.graduationPass + ' 人 / 未通过 ' + d.graduationFail + ' 人', '按培养方案四条规则判定') +
        infoItem('休学人数', d.suspended + ' 人', '含审批通过后自动回写的学籍状态') +
        infoItem('数据规模', '120 名学生 · 1200 条成绩', '分页查询与条件筛选已在学籍档案页验证') +
        '</div></div>';
}

function kpi(label, value, unit, foot, accent, kind) {
    return '<div class="card kpi ' + (kind || '') + '">' +
        '<span class="spark-accent"></span>' +
        '<div class="label"><i>' + icon('grid', 12) + '</i>' + label + '</div>' +
        '<div class="value">' + value + '<small>' + (unit || '') + '</small></div>' +
        '<div class="foot">' + esc(foot) + '</div></div>';
}

function panel(title, script, body) {
    return '<div class="card panel"><div class="panel-head"><h3>' + title + '</h3>' +
        '<span class="script">' + script + '</span></div>' + body + '</div>';
}

function infoItem(k, v, hint) {
    return '<div class="info-item"><div class="k">' + esc(k) + '</div><div class="v">' + esc(v) + '</div>' +
        (hint ? '<div class="tiny" style="margin-top:3px">' + esc(hint) + '</div>' : '') + '</div>';
}

/* ---------- 5.2 学籍档案 ---------- */
async function viewStudents() {
    const meta = await ensureMeta();
    const res = await API.get('/api/students/page', {
        page: STATE.students.page,
        size: STATE.students.size,
        keyword: STATE.students.keyword,
        classId: STATE.students.classId,
        status: STATE.students.status
    });
    STATE.students.total = res.total;

    const classOptions = meta.classes.map(function (c) {
        return '<option value="' + c.id + '"' + (String(STATE.students.classId) === String(c.id) ? ' selected' : '') + '>' + esc(c.label) + '</option>';
    }).join('');

    const rows = res.records.map(function (s) {
        const initial = (s.name || '?').slice(0, 1);
        return '<tr>' +
            '<td style="font-family:Consolas,monospace">' + esc(s.studentNo) + '</td>' +
            '<td><div class="name-cell"><div class="avatar ' + (s.gender === '女' ? 'girl' : '') + '">' + initial + '</div>' +
            '<div><div style="font-weight:600">' + esc(s.name) + '</div><div class="tiny">' + esc(s.gender) + ' · ' + s.enrollYear + '级</div></div></div></td>' +
            '<td>' + esc(s.className) + '</td>' +
            '<td>' + esc(s.majorName) + '<div class="tiny">' + esc(s.deptName) + '</div></td>' +
            '<td>' + statusChip(s.status) + '</td>' +
            '<td class="tiny">' + esc(n(s.phone)) + '</td>' +
            '<td><div class="ops">' +
            '<button class="btn btn-soft btn-sm" data-act="student-detail" data-id="' + s.id + '">详情</button>' +
            (API.has('student:edit') ? '<button class="btn btn-ghost btn-sm" data-act="student-edit" data-id="' + s.id + '">编辑</button>' : '') +
            '</div></td></tr>';
    }).join('');

    return '' +
        '<div class="card toolbar">' +
        '<input class="input-sm" id="f-keyword" placeholder="学号 / 姓名" value="' + esc(STATE.students.keyword) + '">' +
        '<select class="input-sm" id="f-class"><option value="">全部班级</option>' + classOptions + '</select>' +
        '<select class="input-sm" id="f-status">' +
        ['', '在读', '休学', '转专业', '退学'].map(function (v) {
            return '<option value="' + v + '"' + (STATE.students.status === v ? ' selected' : '') + '>' + (v || '全部状态') + '</option>';
        }).join('') + '</select>' +
        '<button class="btn btn-primary btn-sm" data-act="student-search">查询</button>' +
        '<button class="btn btn-soft btn-sm" data-act="student-reset">重置</button>' +
        '<div class="grow"></div>' +
        (API.has('student:edit') ? '<button class="btn btn-orange btn-sm" data-act="student-new">+ 新增学籍</button>' : '') +
        '</div>' +

        '<div class="card" style="padding:16px 16px 8px">' +
        '<div class="table-wrap"><table class="table"><thead><tr>' +
        '<th>学号</th><th>姓名</th><th>班级</th><th>专业 / 院系</th><th>学籍状态</th><th>联系电话</th><th style="width:130px">操作</th>' +
        '</tr></thead><tbody>' + (rows || emptyRow(7)) + '</tbody></table></div>' +
        pager(res, 'students') +
        '</div>';
}

/* ---------- 5.3 我的学籍（学生角色） ---------- */
async function viewMine() {
    const detail = await API.get('/api/students/me');
    return '<div class="card" style="padding:24px">' + studentDetailHtml(detail) + '</div>';
}

/* ---------- 5.4 异动审批 ---------- */
async function viewChanges() {
    const meta = await ensureMeta();
    const res = await API.get('/api/status-changes/page', {
        page: STATE.changes.page,
        size: STATE.changes.size,
        status: STATE.changes.status,
        changeType: STATE.changes.type
    });
    STATE.changes.total = res.total;

    const rows = res.records.map(function (c) {
        let ops = '<button class="btn btn-soft btn-sm" data-act="change-view" data-id="' + c.id + '">查看</button>';
        if (c.status === 'DRAFT') {
            ops += '<button class="btn btn-ghost btn-sm" data-act="change-submit" data-id="' + c.id + '">提交</button>';
        }
        if (c.status === 'PENDING' && API.has('change:audit')) {
            ops += '<button class="btn btn-primary btn-sm" data-act="change-audit" data-id="' + c.id + '">审核</button>';
        }
        if (c.status === 'APPROVED') {
            ops += '<button class="btn btn-ghost btn-sm" data-act="change-archive" data-id="' + c.id + '">归档</button>';
        }
        return '<tr>' +
            '<td style="font-family:Consolas,monospace">#' + String(c.id).padStart(3, '0') + '</td>' +
            '<td><div style="font-weight:600">' + esc(c.studentName) + '</div><div class="tiny">' + esc(c.studentNo) + '</div></td>' +
            '<td>' + esc(c.className) + '</td>' +
            '<td><span class="tag tag-blue">' + esc(c.changeType) + '</span></td>' +
            '<td>' + chChip(c.status) + '</td>' +
            '<td class="tiny">' + esc(n(c.applyTime)) + '</td>' +
            '<td class="tiny">' + esc(n(c.auditBy)) + '</td>' +
            '<td><div class="ops">' + ops + '</div></td></tr>';
    }).join('');

    return '' +
        '<div class="card toolbar">' +
        '<select class="input-sm" id="f-ch-status">' +
        [['', '全部状态'], ['DRAFT', '草稿'], ['PENDING', '待审核'], ['APPROVED', '已通过'], ['REJECTED', '已驳回'], ['ARCHIVED', '已归档']]
            .map(function (p) { return '<option value="' + p[0] + '"' + (STATE.changes.status === p[0] ? ' selected' : '') + '>' + p[1] + '</option>'; }).join('') +
        '</select>' +
        '<select class="input-sm" id="f-ch-type">' +
        [''].concat(meta.changeTypes).map(function (v) {
            return '<option value="' + v + '"' + (STATE.changes.type === v ? ' selected' : '') + '>' + (v || '全部类型') + '</option>';
        }).join('') + '</select>' +
        '<button class="btn btn-primary btn-sm" data-act="change-search">筛选</button>' +
        '<div class="grow"></div>' +
        '<div class="tiny">状态机：草稿 → 待审核 → 通过 / 驳回 → 归档</div>' +
        '</div>' +

        '<div class="card" style="padding:16px 16px 8px">' +
        '<div class="table-wrap"><table class="table"><thead><tr>' +
        '<th>单号</th><th>学生</th><th>班级</th><th>类型</th><th>状态</th><th>申请时间</th><th>审核人</th><th style="width:190px">操作</th>' +
        '</tr></thead><tbody>' + (rows || emptyRow(8)) + '</tbody></table></div>' +
        pager(res, 'changes') +
        '</div>';
}

/* ---------- 5.5 毕业审核 ---------- */
async function viewGraduation() {
    const meta = await ensureMeta();
    const res = await API.get('/api/graduation/page', {
        page: STATE.grad.page, size: STATE.grad.size, result: STATE.grad.result
    });
    STATE.grad.total = res.total;

    const majorOptions = meta.majors.map(function (m) {
        return '<option value="' + m.id + '"' + (String(STATE.college.majorId) === String(m.id) ? ' selected' : '') + '>' + esc(m.label) + '</option>';
    }).join('');

    const rows = res.records.map(function (g) {
        return '<tr>' +
            '<td style="font-family:Consolas,monospace">' + esc(g.studentNo) + '</td>' +
            '<td style="font-weight:600">' + esc(g.studentName) + '</td>' +
            '<td>' + esc(g.majorName) + '<div class="tiny">' + g.grade + '级</div></td>' +
            '<td>' + (g.result === 'PASS' ? '<span class="tag tag-mint">通过</span>' : '<span class="tag tag-pink">未通过</span>') + '</td>' +
            '<td>' + (g.totalCredit === null ? '—' : g.totalCredit) + '</td>' +
            '<td>' + (g.gpa === null ? '—' : g.gpa) + '</td>' +
            '<td class="tiny" style="max-width:280px">' + esc(g.failReason || '—') + '</td>' +
            '<td class="tiny">' + esc(n(g.auditTime)) + '</td></tr>';
    }).join('');

    return '' +
        '<div class="card toolbar">' +
        '<select class="input-sm" id="f-major">' + majorOptions + '</select>' +
        '<select class="input-sm" id="f-grade">' +
        [2023, 2024].map(function (y) { return '<option value="' + y + '"' + (STATE.college.grade === y ? ' selected' : '') + '>' + y + ' 级</option>'; }).join('') +
        '</select>' +
        '<button class="btn btn-orange btn-sm" data-act="grad-batch">批量预审</button>' +
        '<div class="grow"></div>' +
        '<select class="input-sm" id="f-grad-result">' +
        [['', '全部结论'], ['PASS', '通过'], ['FAIL', '未通过']].map(function (p) {
            return '<option value="' + p[0] + '"' + (STATE.grad.result === p[0] ? ' selected' : '') + '>' + p[1] + '</option>';
        }).join('') + '</select>' +
        '<button class="btn btn-ghost btn-sm" data-act="grad-filter">筛选</button>' +
        '</div>' +

        '<div class="card" style="padding:18px 18px 10px">' +
        '<div class="panel-head" style="margin-bottom:8px"><h3 style="font-size:13.5px">判定规则</h3>' +
        '<span class="script">4 rules</span></div>' +
        '<div class="tiny" style="margin-bottom:14px;line-height:1.9">① 已修总学分 ≥ 方案总学分　② 必修学分达标　' +
        '③ 选修学分达标　④ 平均绩点 ≥ 方案最低绩点（默认 2.00）。四条全部满足才判「通过」。</div>' +
        '<div class="table-wrap"><table class="table"><thead><tr>' +
        '<th>学号</th><th>姓名</th><th>专业</th><th>结论</th><th>已修学分</th><th>GPA</th><th>未通过原因</th><th>审核时间</th>' +
        '</tr></thead><tbody>' + (rows || emptyRow(8)) + '</tbody></table></div>' +
        pager(res, 'grad') +
        '</div>';
}

/* ---------- 5.6 学业预警 ---------- */
async function viewWarnings() {
    const meta = await ensureMeta();
    const res = await API.get('/api/warnings/page', {
        page: STATE.warns.page, size: STATE.warns.size, status: STATE.warns.status, type: STATE.warns.type
    });
    STATE.warns.total = res.total;

    const rows = res.records.map(function (w) {
        return '<tr>' +
            '<td style="font-weight:600">' + esc(w.studentName) + '<div class="tiny">' + esc(w.studentNo) + '</div></td>' +
            '<td>' + esc(w.className) + '</td>' +
            '<td class="tiny">' + esc(w.semester) + '</td>' +
            '<td><span class="tag ' + (w.warningType === '成绩预警' ? 'tag-orange' : 'tag-pink') + '">' + esc(w.warningType) + '</span></td>' +
            '<td class="tiny" style="max-width:320px">' + esc(w.detail) + '</td>' +
            '<td>' + (w.status === '已处理' ? '<span class="tag tag-mint">已处理</span>' : '<span class="tag tag-gray">未处理</span>') + '</td>' +
            '<td class="tiny">' + esc(n(w.createdAt)) + '</td>' +
            '<td>' + (w.status === '未处理' && isAffairs()
                ? '<button class="btn btn-soft btn-sm" data-act="warn-handle" data-id="' + w.id + '">标记处理</button>' : '') + '</td></tr>';
    }).join('');

    const semOptions = meta.semesters.map(function (s) {
        return '<option value="' + s + '">' + s + '</option>';
    }).join('');

    return '' +
        '<div class="card toolbar">' +
        '<select class="input-sm" id="f-semester">' + semOptions + '</select>' +
        '<button class="btn btn-orange btn-sm" data-act="warn-generate">重新生成预警</button>' +
        '<div class="grow"></div>' +
        '<select class="input-sm" id="f-w-status">' +
        [['', '全部状态'], ['未处理', '未处理'], ['已处理', '已处理']].map(function (p) {
            return '<option value="' + p[0] + '"' + (STATE.warns.status === p[0] ? ' selected' : '') + '>' + p[1] + '</option>';
        }).join('') + '</select>' +
        '<select class="input-sm" id="f-w-type">' +
        [['', '全部类型'], ['成绩预警', '成绩预警'], ['学分预警', '学分预警']].map(function (p) {
            return '<option value="' + p[0] + '"' + (STATE.warns.type === p[0] ? ' selected' : '') + '>' + p[1] + '</option>';
        }).join('') + '</select>' +
        '<button class="btn btn-ghost btn-sm" data-act="warn-filter">筛选</button>' +
        '</div>' +

        '<div class="card" style="padding:16px 16px 8px">' +
        '<div class="table-wrap"><table class="table"><thead><tr>' +
        '<th>学生</th><th>班级</th><th>学期</th><th>类型</th><th>预警说明</th><th>状态</th><th>生成时间</th><th></th>' +
        '</tr></thead><tbody>' + (rows || emptyRow(8)) + '</tbody></table></div>' +
        pager(res, 'warns') +
        '</div>';
}

/* ---------- 5.7 关于 / 代码导览 ---------- */
function viewAbout() {
    const apis = [
        ['POST', '/api/auth/login', '登录，签发 JWT', '否'],
        ['GET', '/api/auth/me', '当前用户与权限码', '是'],
        ['GET', '/api/students/page', '学籍分页 + 条件查询', '是'],
        ['GET', '/api/students/{id}', '学籍详情（含异动与学分）', '是'],
        ['GET', '/api/students/me', '学生查本人档案', '是'],
        ['POST', '/api/students', '新增学籍', '是'],
        ['PUT', '/api/students/{id}', '修改学籍', '是'],
        ['DELETE', '/api/students/{id}', '删除学籍（外键保护）', '是'],
        ['GET', '/api/status-changes/page', '异动申请分页', '是'],
        ['POST', '/api/status-changes', '创建草稿', '是'],
        ['POST', '/api/status-changes/{id}/submit', '提交审批', '是'],
        ['POST', '/api/status-changes/{id}/audit', '审核（通过/驳回）', '是'],
        ['POST', '/api/status-changes/{id}/archive', '归档', '是'],
        ['GET', '/api/credits/{studentId}', '学分进度与 GPA', '是'],
        ['POST', '/api/graduation/audit/batch', '批量毕业预审', '是'],
        ['GET', '/api/graduation/page', '预审结果分页', '是'],
        ['GET', '/api/warnings/page', '预警列表', '是'],
        ['POST', '/api/warnings/generate', '按规则生成预警', '是'],
        ['GET', '/api/dashboard/summary', '驾驶舱聚合数据', '是'],
        ['GET', '/api/meta', '院系/专业/班级/学期', '是']
    ];

    return '' +
        '<div class="about-grid">' +
        '<div class="card panel">' +
        '<div class="panel-head"><h3>技术栈</h3><span class="script">Stack</span></div>' +
        '<div class="info-grid">' +
        infoItem('后端', 'Spring Boot 3.2.5 + Spring Security 6', 'JDK 17 运行') +
        infoItem('持久层', 'Spring Data JPA (Hibernate 6.4)', 'ddl-auto=none，表由 SQL 脚本管理') +
        infoItem('数据库', 'MySQL 8.0 · edu_affairs', '13 张表，含 2 张多对多拆解表') +
        infoItem('鉴权', 'JWT (jjwt 0.12.6) + RBAC', 'Authorization: Bearer <token>') +
        infoItem('前端', '原生 HTML / CSS / JS', '零依赖、离线可用，图表手写 SVG') +
        infoItem('后端端口', 'http://localhost:8317', '前端由同一服务托管在 /') +
        '</div></div>' +

        '<div class="card panel">' +
        '<div class="panel-head"><h3>代码怎么读</h3><span class="script">Guide</span></div>' +
        '<div class="tiny" style="line-height:2">' +
        '① 先看 <b>domain</b> 包：13 个实体就是 13 张表，字段注释对应数据字典。<br>' +
        '② 再看 <b>repository</b>：方法名即查询语义，join fetch 解决 N+1。<br>' +
        '③ <b>service</b> 是业务核心：状态机在 StatusChangeService，学分口径在 CreditService，' +
        '毕业规则在 GraduationService。<br>' +
        '④ <b>web</b> 只做收参数与 @PreAuthorize 鉴权。<br>' +
        '⑤ 前端：index.html 是骨架，app.js 按 hash 路由渲染视图，charts.js 把数据画成 SVG。' +
        '</div></div>' +
        '</div>' +

        '<div class="card panel" style="margin-top:16px">' +
        '<div class="panel-head"><h3>接口清单</h3><span class="script">RESTful API</span></div>' +
        '<div class="api-list">' + apis.map(function (a) {
            return '<div class="api-row"><span class="m ' + a[0].toLowerCase() + '">' + a[0] + '</span>' +
                '<code>' + a[1] + '</code><span class="auth">' + a[2] + (a[3] === '是' ? ' · 需鉴权' : ' · 公开') + '</span></div>';
        }).join('') + '</div></div>' +

        '<div class="card panel" style="margin-top:16px">' +
        '<div class="panel-head"><h3>小组分工</h3><span class="script">5 人</span></div>' +
        '<div class="about-grid">' +
        roleCard('A', '后端核心（难点）', '数据库设计、JWT + RBAC 鉴权、异动审批状态机与乐观锁、毕业审核规则。', 'service/StatusChangeService.java · config/SecurityConfig.java', 'o') +
        roleCard('B', '前端与可视化', '整体视觉、驾驶舱、手写 SVG 图表、交互与联调。', 'static/assets/app.js · charts.js · style.css', '') +
        roleCard('C', '登录与样式', '登录页、配色变量、卡片与标签组件；照着注释讲清楚即可。', 'static/index.html · style.css 顶部变量区', 'l') +
        roleCard('D', '学籍列表页', '学生分页查询与条件筛选、新增/编辑表单（模板化 CRUD）。', 'web/StudentController.java · viewStudents()', '') +
        roleCard('E', '数据库与文档', '建表脚本、种子数据、数据字典与 ER 图；跑一遍脚本即可。', 'sql/01_schema.sql · sql/02_seed.sql', 'o') +
        '</div></div>';
}

function roleCard(idx, title, desc, files, cls) {
    return '<div class="card role-card ' + (cls || '') + '">' +
        '<div class="idx">' + idx + '</div>' +
        '<div><h4>' + esc(title) + '</h4><p>' + esc(desc) + '</p>' +
        '<div class="files">' + esc(files) + '</div></div></div>';
}

/* ============================ 6. 弹窗与表单 ============================ */

function openModal(html, wide) {
    const root = document.getElementById('modal-root');
    root.innerHTML = '<div class="overlay" data-act="overlay"><div class="modal ' + (wide ? 'wide' : '') + '">' + html + '</div></div>';
    document.body.style.overflow = 'hidden';
}

function closeModal() {
    document.getElementById('modal-root').innerHTML = '';
    document.body.style.overflow = '';
}

function modalHead(title, sub) {
    return '<div class="modal-head"><div><h3>' + esc(title) + '</h3>' +
        (sub ? '<div class="sub">' + esc(sub) + '</div>' : '') + '</div>' +
        '<button class="modal-close" data-act="close-modal">×</button></div>';
}

/* ---------- 学籍详情 ---------- */
function studentDetailHtml(d) {
    const b = d.base;
    const c = d.credit;

    const changes = d.changes.length ? d.changes.map(function (ch) {
        const cls = ch.status === 'REJECTED' ? 'rejected' : (ch.status === 'ARCHIVED' ? 'archived' : '');
        return '<div class="tl-item ' + cls + '">' +
            '<div class="tl-top"><strong>' + esc(ch.changeType) + '</strong>' + chChip(ch.status) +
            '<span class="tl-time">' + esc(n(ch.applyTime)) + '</span></div>' +
            '<div class="tl-reason">' + esc(ch.reason) + '</div>' +
            (ch.auditOpinion ? '<div class="tl-reason tiny">审核意见：' + esc(ch.auditOpinion) + ' · ' + esc(n(ch.auditBy)) + '</div>' : '') +
            '</div>';
    }).join('') : '<div class="tiny">暂无学籍异动记录</div>';

    const courseRows = (c.courses || []).slice(0, 14).map(function (x) {
        return '<tr><td style="font-family:Consolas,monospace">' + esc(x.courseNo) + '</td>' +
            '<td>' + esc(x.courseName) + '</td><td>' + esc(x.courseType) + '</td><td>' + x.credit + '</td>' +
            '<td>' + (x.score === null ? '—' : x.score) + '</td>' +
            '<td>' + (x.gradePoint === null ? '—' : x.gradePoint) + '</td>' +
            '<td>' + (x.pass === true ? '<span class="tag tag-mint">通过</span>' : (x.score === null ? '<span class="tag tag-gray">未修</span>' : '<span class="tag tag-pink">未通过</span>')) + '</td></tr>';
    }).join('');

    return '' +
        '<div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap">' +
        '<div class="avatar" style="width:52px;height:52px;border-radius:16px;display:grid;place-items:center;color:#fff;font-weight:700;font-size:18px;background:linear-gradient(135deg,#7fb0ff,#2b6be8)">' + (b.name || '?').slice(0, 1) + '</div>' +
        '<div><div style="font-size:19px;font-weight:800;letter-spacing:1px">' + esc(b.name) + '　' + statusChip(b.status) + '</div>' +
        '<div class="tiny" style="margin-top:4px">' + esc(b.studentNo) + ' · ' + esc(b.className) + ' · ' + esc(b.majorName) + '</div></div>' +
        '</div>' +

        '<div class="section-title">基本信息</div>' +
        '<div class="info-grid">' +
        infoItem('院系', b.deptName) +
        infoItem('入学年份', b.enrollYear + ' 级') +
        infoItem('性别', b.gender) +
        infoItem('联系电话', n(b.phone)) +
        infoItem('邮箱', n(b.email)) +
        infoItem('累计绩点 GPA', c.gpa + ' / 4.0') +
        '</div>' +

        '<div class="section-title">学分进度</div>' +
        '<div class="credit-box">' +
        '<div class="ring">' + Charts.ring(c.percent) +
        '<div class="ring-text"><div><strong>' + c.percent + '%</strong><br><span>CREDITS</span></div></div></div>' +
        '<div class="credit-facts">' +
        barRow('总学分', c.earnedCredit, c.requiredCredit, '') +
        barRow('必修学分', c.earnedRequired, c.requiredRequired, 'orange') +
        barRow('选修学分', Math.max(0, c.earnedCredit - c.earnedRequired), Math.max(0, c.requiredCredit - c.requiredRequired), 'lime') +
        '</div></div>' +

        '<div class="section-title">课程成绩</div>' +
        '<div class="table-wrap" style="max-height:260px;overflow:auto">' +
        '<table class="table"><thead><tr><th>课程号</th><th>课程名</th><th>性质</th><th>学分</th><th>成绩</th><th>绩点</th><th>结果</th></tr></thead>' +
        '<tbody>' + (courseRows || emptyRow(7)) + '</tbody></table></div>' +

        '<div class="section-title">学籍异动</div>' +
        '<div class="timeline">' + changes + '</div>';
}

function barRow(label, got, need, cls) {
    const p = need > 0 ? Math.min(100, Math.round(got / need * 100)) : 0;
    return '<div class="bar-row"><div class="t"><span>' + label + '</span><span>' + got + ' / ' + need + '</span></div>' +
        '<div class="bar ' + (cls || '') + '"><i style="width:' + p + '%"></i></div></div>';
}

/* ---------- 学籍新增 / 编辑 ---------- */
function studentFormModal(student) {
    const meta = STATE.meta;
    const isEdit = !!student;
    const s = student || {};
    const classOptions = meta.classes.map(function (c) {
        return '<option value="' + c.id + '"' + (String(s.classId) === String(c.id) ? ' selected' : '') + '>' + esc(c.label) + '</option>';
    }).join('');

    openModal(modalHead(isEdit ? '编辑学籍' : '新增学籍', '保存后会写入 student 表，学号唯一性由后端校验') +
        '<div class="form-grid">' +
        '<div class="field"><label>学号</label><input id="m-no" value="' + esc(s.studentNo || '') + '" placeholder="如 2025010101"></div>' +
        '<div class="field"><label>姓名</label><input id="m-name" value="' + esc(s.name || '') + '"></div>' +
        '<div class="field"><label>性别</label><select id="m-gender"><option' + (s.gender === '男' ? ' selected' : '') + '>男</option><option' + (s.gender === '女' ? ' selected' : '') + '>女</option></select></div>' +
        '<div class="field"><label>班级</label><select id="m-class">' + classOptions + '</select></div>' +
        '<div class="field"><label>入学年份</label><input id="m-year" type="number" value="' + (s.enrollYear || 2024) + '"></div>' +
        '<div class="field"><label>学籍状态</label><select id="m-status">' +
        ['在读', '休学', '转专业', '退学', '毕业'].map(function (v) {
            return '<option' + (s.status === v ? ' selected' : '') + '>' + v + '</option>';
        }).join('') + '</select></div>' +
        '<div class="field"><label>联系电话</label><input id="m-phone" value="' + esc(s.phone || '') + '"></div>' +
        '<div class="field"><label>邮箱</label><input id="m-email" value="' + esc(s.email || '') + '"></div>' +
        '</div>' +
        '<div class="modal-foot">' +
        '<button class="btn btn-ghost" data-act="close-modal">取消</button>' +
        '<button class="btn btn-primary" data-act="student-save" data-id="' + (s.id || '') + '">保存</button>' +
        '</div>');
}

/* ---------- 异动申请 ---------- */
async function changeApplyModal() {
    const meta = STATE.meta;
    const page = await API.get('/api/students/page', { page: 1, size: 100 });
    const options = page.records.map(function (s) {
        return '<option value="' + s.id + '">' + esc(s.studentNo + ' ' + s.name + '（' + s.className + '）') + '</option>';
    }).join('');

    openModal(modalHead('新建异动申请', '先保存为草稿，确认后再提交审批') +
        '<div class="form-grid">' +
        '<div class="field full"><label>申请学生</label><select id="m-stu">' + options + '</select></div>' +
        '<div class="field"><label>异动类型</label><select id="m-type">' +
        meta.changeTypes.map(function (t) { return '<option>' + t + '</option>'; }).join('') + '</select></div>' +
        '<div class="field"><label>提示</label><input value="同一学生仅允许一条在途申请" disabled></div>' +
        '<div class="field full"><label>申请原因（至少 6 字）</label>' +
        '<textarea id="m-reason" placeholder="例如：因伤病需要休学一学期进行康复治疗"></textarea></div>' +
        '</div>' +
        '<div class="modal-foot">' +
        '<button class="btn btn-ghost" data-act="close-modal">取消</button>' +
        '<button class="btn btn-primary" data-act="change-save">保存草稿</button>' +
        '</div>');
}

/* ---------- 异动审核 ---------- */
function changeAuditModal(c) {
    openModal(modalHead('审核异动申请 #' + String(c.id).padStart(3, '0'), c.studentName + ' · ' + c.className + ' · ' + c.changeType) +
        '<div class="info-grid" style="margin-bottom:16px">' +
        infoItem('申请时间', n(c.applyTime)) +
        infoItem('当前状态', CH_STATUS[c.status] ? CH_STATUS[c.status][0] : c.status) +
        '</div>' +
        '<div class="field"><label>申请原因</label><div class="tiny" style="line-height:1.9;background:#f7fbff;border-radius:12px;padding:12px">' + esc(c.reason) + '</div></div>' +
        '<div class="field"><label>审核结论</label>' +
        '<div style="display:flex;gap:10px">' +
        '<label class="chip" style="cursor:pointer"><input type="radio" name="m-result" value="APPROVED" checked> 通过（回写学籍状态）</label>' +
        '<label class="chip" style="cursor:pointer"><input type="radio" name="m-result" value="REJECTED"> 驳回（必须写意见）</label>' +
        '</div></div>' +
        '<div class="field"><label>审核意见</label><textarea id="m-opinion" placeholder="通过可留空；驳回必填"></textarea></div>' +
        '<div class="modal-foot">' +
        '<button class="btn btn-ghost" data-act="close-modal">取消</button>' +
        '<button class="btn btn-primary" data-act="change-confirm-audit" data-id="' + c.id + '" data-version="' + c.version + '">提交审核</button>' +
        '</div>');
}

/* 只读查看异动详情 */
function changeViewModal(c) {
    openModal(modalHead('异动申请 #' + String(c.id).padStart(3, '0'), c.studentName + ' · ' + c.changeType) +
        '<div class="info-grid">' +
        infoItem('学生', c.studentName + '（' + c.studentNo + '）') +
        infoItem('班级', c.className) +
        infoItem('状态', CH_STATUS[c.status] ? CH_STATUS[c.status][0] : c.status) +
        infoItem('申请时间', n(c.applyTime)) +
        infoItem('审核人', n(c.auditBy)) +
        infoItem('审核时间', n(c.auditTime)) +
        infoItem('归档时间', n(c.archiveTime)) +
        infoItem('版本号', 'v' + c.version) +
        '</div>' +
        '<div class="section-title">申请原因</div>' +
        '<div class="tiny" style="line-height:1.9">' + esc(c.reason) + '</div>' +
        (c.auditOpinion ? '<div class="section-title">审核意见</div><div class="tiny" style="line-height:1.9">' + esc(c.auditOpinion) + '</div>' : '') +
        '<div class="modal-foot"><button class="btn btn-primary" data-act="close-modal">知道了</button></div>');
}

/* ============================ 7. 通用片段 ============================ */

function emptyRow(cols) {
    return '<tr><td colspan="' + cols + '"><div class="empty">' +
        '<span class="sparkle"></span><div>没有符合条件的数据</div></div></td></tr>';
}

function pager(res, target) {
    const pages = Math.max(1, Math.ceil(res.total / res.size));
    return '<div class="pager">' +
        '<span>共 <b>' + res.total + '</b> 条 · 第 <span class="cur">' + res.current + '</span> / ' + pages + ' 页</span>' +
        '<span class="grow"></span>' +
        '<button data-act="page" data-target="' + target + '" data-page="' + (res.current - 1) + '"' + (res.current <= 1 ? ' disabled' : '') + '>上一页</button>' +
        '<button data-act="page" data-target="' + target + '" data-page="' + (res.current + 1) + '"' + (res.current >= pages ? ' disabled' : '') + '>下一页</button>' +
        '</div>';
}

/* ============================ 8. 事件派发 ============================ */

const RENDERERS = {
    dashboard: viewDashboard,
    students: viewStudents,
    changes: viewChanges,
    graduation: viewGraduation,
    warnings: viewWarnings,
    mine: viewMine,
    about: async function () { return viewAbout(); }
};

const BINDERS = {
    students: function () {
        const kw = document.getElementById('f-keyword');
        if (kw) kw.addEventListener('keydown', function (e) { if (e.key === 'Enter') { STATE.students.keyword = kw.value.trim(); STATE.students.page = 1; route(); } });
        const cls = document.getElementById('f-class');
        if (cls) cls.addEventListener('change', function () { STATE.students.classId = cls.value; STATE.students.page = 1; route(); });
        const st = document.getElementById('f-status');
        if (st) st.addEventListener('change', function () { STATE.students.status = st.value; STATE.students.page = 1; route(); });
    },
    changes: function () {
        const st = document.getElementById('f-ch-status');
        if (st) st.addEventListener('change', function () { STATE.changes.status = st.value; STATE.changes.page = 1; route(); });
        const tp = document.getElementById('f-ch-type');
        if (tp) tp.addEventListener('change', function () { STATE.changes.type = tp.value; STATE.changes.page = 1; route(); });
    },
    warnings: function () {
        const st = document.getElementById('f-w-status');
        if (st) st.addEventListener('change', function () { STATE.warns.status = st.value; STATE.warns.page = 1; route(); });
        const tp = document.getElementById('f-w-type');
        if (tp) tp.addEventListener('change', function () { STATE.warns.type = tp.value; STATE.warns.page = 1; route(); });
    },
    graduation: function () {
        const m = document.getElementById('f-major');
        if (m) m.addEventListener('change', function () { STATE.college.majorId = Number(m.value); });
        const g = document.getElementById('f-grade');
        if (g) g.addEventListener('change', function () { STATE.college.grade = Number(g.value); });
        const r = document.getElementById('f-grad-result');
        if (r) r.addEventListener('change', function () { STATE.grad.result = r.value; STATE.grad.page = 1; route(); });
    }
};

document.addEventListener('click', async function (e) {
    const el = e.target.closest('[data-act]');
    if (!el) return;
    const act = el.dataset.act;
    const id = el.dataset.id;

    try {
        switch (act) {
            case 'overlay':
                if (e.target === el) closeModal();
                break;
            case 'close-modal':
                closeModal();
                break;

            /* ---- 分页 ---- */
            case 'page': {
                const target = el.dataset.target;
                const page = Number(el.dataset.page);
                if (target === 'students') STATE.students.page = page;
                if (target === 'changes') STATE.changes.page = page;
                if (target === 'grad') STATE.grad.page = page;
                if (target === 'warns') STATE.warns.page = page;
                route();
                break;
            }

            /* ---- 学籍 ---- */
            case 'student-search': {
                const kw = document.getElementById('f-keyword');
                STATE.students.keyword = kw ? kw.value.trim() : '';
                STATE.students.page = 1;
                route();
                break;
            }
            case 'student-reset':
                STATE.students.keyword = '';
                STATE.students.classId = '';
                STATE.students.status = '';
                STATE.students.page = 1;
                route();
                break;
            case 'student-new':
                studentFormModal(null);
                break;
            case 'student-edit': {
                const detail = await API.get('/api/students/' + id);
                studentFormModal(detail.base);
                break;
            }
            case 'student-detail': {
                const detail = await API.get('/api/students/' + id);
                openModal(modalHead('学籍详情', '档案 / 学分 / 异动 三合一') + studentDetailHtml(detail) +
                    '<div class="modal-foot"><button class="btn btn-ghost" data-act="close-modal">关闭</button></div>', true);
                break;
            }
            case 'student-save': {
                const payload = {
                    studentNo: document.getElementById('m-no').value.trim(),
                    name: document.getElementById('m-name').value.trim(),
                    gender: document.getElementById('m-gender').value,
                    classId: Number(document.getElementById('m-class').value),
                    enrollYear: Number(document.getElementById('m-year').value),
                    status: document.getElementById('m-status').value,
                    phone: document.getElementById('m-phone').value.trim(),
                    email: document.getElementById('m-email').value.trim()
                };
                if (id) await API.put('/api/students/' + id, payload);
                else await API.post('/api/students', payload);
                closeModal();
                toast(id ? '已保存修改' : '新增学籍成功');
                route();
                break;
            }

            /* ---- 异动 ---- */
            case 'change-new':
                await changeApplyModal();
                break;
            case 'change-save': {
                const payload = {
                    studentId: Number(document.getElementById('m-stu').value),
                    changeType: document.getElementById('m-type').value,
                    reason: document.getElementById('m-reason').value.trim()
                };
                await API.post('/api/status-changes', payload);
                closeModal();
                toast('已保存为草稿，可点「提交」进入审批');
                STATE.changes.page = 1;
                route();
                break;
            }
            case 'change-submit':
                await API.post('/api/status-changes/' + id + '/submit', {});
                toast('已提交审批');
                route();
                break;
            case 'change-audit': {
                const rec = await API.get('/api/status-changes/' + id);
                changeAuditModal(rec);
                break;
            }
            case 'change-view': {
                const rec = await API.get('/api/status-changes/' + id);
                changeViewModal(rec);
                break;
            }
            case 'change-confirm-audit': {
                const result = document.querySelector('input[name="m-result"]:checked').value;
                const opinion = document.getElementById('m-opinion').value.trim();
                await API.post('/api/status-changes/' + id + '/audit', {
                    result: result,
                    opinion: opinion,
                    version: Number(el.dataset.version)
                });
                closeModal();
                toast(result === 'APPROVED' ? '已通过，学籍状态已同步' : '已驳回');
                route();
                break;
            }
            case 'change-archive':
                await API.post('/api/status-changes/' + id + '/archive', {});
                toast('已归档');
                route();
                break;

            /* ---- 毕业审核 ---- */
            case 'grad-batch': {
                el.disabled = true;
                el.textContent = '计算中…';
                const r = await API.post('/api/graduation/audit/batch?majorId=' + STATE.college.majorId + '&grade=' + STATE.college.grade, {});
                toast('预审完成：共 ' + r.total + ' 人，通过 ' + r.pass + '，未通过 ' + r.fail);
                STATE.grad.page = 1;
                await route();
                break;
            }
            case 'grad-filter':
                STATE.grad.page = 1;
                route();
                break;

            /* ---- 预警 ---- */
            case 'warn-generate': {
                const sem = document.getElementById('f-semester').value;
                el.disabled = true;
                el.textContent = '生成中…';
                const created = await API.post('/api/warnings/generate?semester=' + encodeURIComponent(sem), {});
                toast('已按规则生成 ' + created + ' 条预警');
                STATE.warns.page = 1;
                await route();
                break;
            }
            case 'warn-handle':
                await API.post('/api/warnings/' + id + '/handle', {});
                toast('已标记为处理');
                route();
                break;
            case 'warn-filter':
                STATE.warns.page = 1;
                route();
                break;
        }
    } catch (err) {
        toast(err.message, 'err');
        if (el.tagName === 'BUTTON') {
            el.disabled = false;
            el.textContent = el.textContent.replace('计算中…', '批量预审').replace('生成中…', '重新生成预警');
        }
    }
});

/* ============================ 9. 启动 ============================ */

document.getElementById('login-form').addEventListener('submit', function (e) {
    e.preventDefault();
    doLogin(document.getElementById('username').value.trim(), document.getElementById('password').value);
});

document.querySelectorAll('#demo-chips .chip').forEach(function (chip) {
    chip.addEventListener('click', function () {
        document.getElementById('username').value = chip.dataset.u;
        document.getElementById('password').value = '123456';
    });
});

document.getElementById('logout-btn').addEventListener('click', logout);

function onUnauthorized() {
    showLogin();
    toast('登录状态已失效，请重新登录', 'warn');
}

window.addEventListener('hashchange', function () {
    if (API.token()) route();
});

(async function boot() {
    if (API.token()) {
        try {
            const user = await API.get('/api/auth/me');
            API.setUser(user);
            await enterApp();
            return;
        } catch (e) {
            API.logout();
        }
    }
    showLogin();
})();
