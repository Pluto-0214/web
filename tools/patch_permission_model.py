# -*- coding: utf-8 -*-
"""权限体系修复：
1) JWT 过滤器把角色的权限码也放进 authorities；
2) 所有 Controller 的 @PreAuthorize 由「角色」改为「权限码」，让管理员在「角色权限」里的配置真正生效；
3) 新增 score:publish / warning:manage 两个权限码（迁移脚本 08）；
4) 前端按钮的可见性也改为按权限码（成绩发布/导入、预警生成/处理），菜单本来已按权限码过滤；
5) 页面刷新时重新拉取用户权限，管理员改完权限后对应角色刷新即可看到新菜单。
"""
import io
import re

WEB = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu\web"
CFG = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu\config"
SVC = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu\service"
FRONT = r"D:\JavaClass\Final_Project\frontend\src"
LOG = []


def rd(path):
    return io.open(path, encoding="utf-8").read()


def wr(path, s):
    io.open(path, "w", encoding="utf-8", newline="\n").write(s)


def expr(spec):
    """spec: 'perm:x' / 'roles:A,B' / 'auth'"""
    if spec == "auth":
        return '@PreAuthorize("isAuthenticated()")'
    if spec.startswith("perm:"):
        return '@PreAuthorize("hasAuthority(\'' + spec[5:] + '\')")'
    if spec.startswith("perms:"):
        parts = spec[6:].split(",")
        return "@PreAuthorize(\"hasAnyAuthority('" + "','".join(parts) + "')\")"
    raise ValueError(spec)


def patch_annotations(filename, specs):
    path = WEB + "\\" + filename
    s = rd(path)
    matches = list(re.finditer(r'@PreAuthorize\("[^"]*"\)', s))
    if len(matches) != len(specs):
        LOG.append("!! %s 注解数 %d 与预期 %d 不符" % (filename, len(matches), len(specs)))
        return
    out = []
    pos = 0
    for m, spec in zip(matches, specs):
        out.append(s[pos:m.start()])
        out.append(expr(spec))
        pos = m.end()
    out.append(s[pos:])
    wr(path, "".join(out))
    LOG.append("ok: %s (%d 处)" % (filename, len(specs)))


# ---------- 1) 控制器权限码 ----------
patch_annotations("ApprovalController.java", ["perm:setting:manage", "perm:setting:manage"])
patch_annotations("DashboardController.java", ["perm:dashboard:view"])
patch_annotations("ExportController.java", ["perm:student:view", "perm:graduation:audit"])
patch_annotations("GraduationController.java", [
    "perm:graduation:audit", "perm:student:self", "perm:student:self", "perm:student:self",
    "perm:graduation:audit", "perm:graduation:audit", "perm:graduation:audit"])
patch_annotations("ImportController.java", [
    "perm:student:edit", "perm:teacher:manage", "perm:score:publish", "perm:user:manage", "auth"])
patch_annotations("LogController.java", ["perm:log:view"])
patch_annotations("NotificationController.java", ["perm:notice:view", "perm:notice:view", "perm:notice:view"])
patch_annotations("RoleController.java", ["perm:role:manage", "perm:role:manage", "perm:role:manage"])
patch_annotations("ScoreController.java", [
    "perm:score:entry", "perm:score:entry", "perm:score:entry", "perm:score:entry", "perm:score:entry",
    "perms:score:entry,score:view", "perm:score:publish", "perm:score:view"])
patch_annotations("SettingController.java", ["perm:setting:manage", "perm:setting:manage"])
patch_annotations("StatusChangeController.java", [
    "perms:change:view,change:apply,change:teacher_audit,change:audit",
    "perms:change:apply,change:view",
    "perms:change:view,change:apply,change:teacher_audit,change:audit",
    "perms:change:apply,change:view",
    "auth", "auth",
    "perms:change:apply,change:view",
    "perms:change:apply,change:view",
    "perm:change:archive"])
patch_annotations("StudentController.java", [
    "perm:student:view", "perm:student:view", "perm:student:edit",
    "perms:student:view,student:self", "perm:student:edit", "perm:student:edit",
    "perm:student:edit", "perm:student:edit", "perm:student:edit"])
patch_annotations("TeacherController.java", ["perm:teacher:manage"] * 5)
patch_annotations("UserController.java", ["perm:user:manage"] * 6)
patch_annotations("WarningController.java", ["perm:warning:view", "perm:warning:manage", "perm:warning:manage"])

# ---------- 2) JwtAuthFilter：把权限码加入 authorities ----------
p = CFG + r"\JwtAuthFilter.java"
s = rd(p)
s = s.replace("""    private final JwtService jwtService;
    private final com.yunorange.edu.repository.SysUserRepository userRepository;

    public JwtAuthFilter(JwtService jwtService, com.yunorange.edu.repository.SysUserRepository userRepository) {
        this.jwtService = jwtService;
        this.userRepository = userRepository;
    }""",
"""    private final JwtService jwtService;
    private final com.yunorange.edu.repository.SysUserRepository userRepository;
    private final com.yunorange.edu.service.PermissionService permissionService;

    public JwtAuthFilter(JwtService jwtService, com.yunorange.edu.repository.SysUserRepository userRepository,
                         com.yunorange.edu.service.PermissionService permissionService) {
        this.jwtService = jwtService;
        this.userRepository = userRepository;
        this.permissionService = permissionService;
    }""")
s = s.replace("""                var auth = new UsernamePasswordAuthenticationToken(
                        username, null, List.of(new SimpleGrantedAuthority("ROLE_" + role)));
                SecurityContextHolder.getContext().setAuthentication(auth);""",
"""                // 同时放入 ROLE_xxx 与权限码：接口按权限码拦截，管理员在「角色权限」里的配置立即生效
                List<SimpleGrantedAuthority> authorities = new java.util.ArrayList<>();
                authorities.add(new SimpleGrantedAuthority("ROLE_" + role));
                for (String perm : permissionService.permissionsOf(role)) {
                    authorities.add(new SimpleGrantedAuthority(perm));
                }
                var auth = new UsernamePasswordAuthenticationToken(username, null, authorities);
                SecurityContextHolder.getContext().setAuthentication(auth);""")
wr(p, s)
LOG.append("ok: JwtAuthFilter 权限码")

# ---------- 3) SecurityConfig 传入 PermissionService ----------
p = CFG + r"\SecurityConfig.java"
s = rd(p)
s = s.replace("""    public SecurityFilterChain filterChain(HttpSecurity http, JwtService jwtService,
                                           com.yunorange.edu.repository.SysUserRepository userRepository) throws Exception {""",
"""    public SecurityFilterChain filterChain(HttpSecurity http, JwtService jwtService,
                                           com.yunorange.edu.repository.SysUserRepository userRepository,
                                           com.yunorange.edu.service.PermissionService permissionService) throws Exception {""")
s = s.replace("""new JwtAuthFilter(jwtService, userRepository)""",
"""new JwtAuthFilter(jwtService, userRepository, permissionService)""")
wr(p, s)
LOG.append("ok: SecurityConfig")

# ---------- 4) PermissionService：保护管理员自己的 role:manage ----------
p = SVC + r"\PermissionService.java"
s = rd(p)
s = s.replace("""        SysRole role = roleRepository.findById(roleCode)
                .orElseThrow(() -> new BusinessException("角色不存在：" + roleCode));""",
"""        SysRole role = roleRepository.findById(roleCode)
                .orElseThrow(() -> new BusinessException("角色不存在：" + roleCode));
        if ("ADMIN".equals(roleCode) && (permCodes == null || !permCodes.contains(ROLE_MANAGE))) {
            throw new BusinessException(409, "系统管理员必须保留「角色权限」权限，否则将无法再进入该页面");
        }""")
wr(p, s)
LOG.append("ok: PermissionService 保护")

# ---------- 5) 权限种子：新增 2 个权限码 ----------
p = r"D:\JavaClass\Final_Project\sql\08_upgrade_v7.sql"
wr(p, """-- =====================================================================
-- 云橙教务 · v7 升级脚本（权限码驱动：成绩发布 / 预警处理）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 08_upgrade_v7.sql
-- =====================================================================
USE edu_affairs;
SET NAMES utf8mb4;

INSERT IGNORE INTO sys_permission (perm_code, perm_name, module) VALUES
  ('score:publish', '成绩发布', '成绩'),
  ('warning:manage', '预警生成与处理', '预警');

INSERT IGNORE INTO sys_role_permission (role_code, perm_code) VALUES
  ('ADMIN', 'score:publish'), ('AFFAIRS', 'score:publish'),
  ('ADMIN', 'warning:manage'), ('AFFAIRS', 'warning:manage');
""")

# ---------- 6) 前端：按钮按权限码显示 ----------
p = FRONT + r"\views\ScoreBoardView.vue"
s = rd(p)
s = s.replace('<el-button v-if="store.isAffairs()" type="warning" @click="importVisible = true">批量导入成绩</el-button>',
              '<el-button v-if="store.has(\'score:publish\')" type="warning" @click="importVisible = true">批量导入成绩</el-button>')
s = s.replace('<template v-if="store.isAffairs()">', '<template v-if="store.has(\'score:publish\')">')
s = s.replace('<span v-if="!store.isAffairs()" class="tiny">', '<span v-if="!store.has(\'score:publish\')" class="tiny">')
wr(p, s)

p = FRONT + r"\views\WarningsView.vue"
s = rd(p)
s = s.replace('<el-button type="warning" :loading="running" @click="generate">重新生成预警</el-button>',
              '<el-button v-if="store.has(\'warning:manage\')" type="warning" :loading="running" @click="generate">重新生成预警</el-button>')
s = s.replace('<el-button v-if="row.status === \'未处理\' && store.isAffairs()" link type="primary" @click="openHandle(row)">',
              '<el-button v-if="row.status === \'未处理\' && store.has(\'warning:manage\')" link type="primary" @click="openHandle(row)">')
wr(p, s)

p = FRONT + r"\views\RolesView.vue"
s = rd(p)
s = s.replace("勾选即授权；保存后该角色的用户重新登录或刷新资料后生效（菜单与按钮会跟着变化）。",
              "勾选即授权；保存后接口立即按新权限拦截，对应角色刷新页面或重新登录后菜单随之变化。系统管理员必须保留「角色权限」权限。")
wr(p, s)

p = FRONT + r"\App.vue"
s = rd(p)
wr(p, """<template>
  <router-view />
</template>

<script setup>
import { onMounted } from 'vue'
import { useUserStore } from './stores/user'

const store = useUserStore()

// 每次刷新页面重新拉取用户与权限：管理员在「角色权限」里改完权限后，
// 对应角色刷新页面即可看到新的菜单与按钮，不需要重新登录。
onMounted(async () => {
  if (!store.token) return
  try {
    await store.fetchMe()
  } catch (e) {
    store.logout()
  }
})
</script>
""")

io.open(r"D:\JavaClass\Final_Project\tools\_patch_perm_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
