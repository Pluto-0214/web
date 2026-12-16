# -*- coding: utf-8 -*-
"""按常理补齐院系：学生=班级所属专业院系；辅导员=所管理班级所属院系；任课老师=教师档案院系。
同时让新建/调整时自动同步，并让辅导员/学生的数据范围仍由「管理班级/本人」决定（不受院系字段影响）。
"""
import io

BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu"
LOG = []


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ---------- ScopeHelper：辅导员按班级范围、学生按本人，不再叠加院系限制；院系隔离用于教务 ----------
p = BASE + r"\service\ScopeHelper.java"
s = rd(p)
s = rep(s, """    public Long deptId() {
        SysUser u = currentUser.get();
        if ("ADMIN".equals(u.getRoleCode())) {
            return null;
        }
        return u.getDeptId();
    }""",
"""    public Long deptId() {
        SysUser u = currentUser.get();
        String role = u.getRoleCode();
        // 管理员看全部；辅导员的数据范围由「管理班级」决定、学生由「本人」决定，
        // 不能用院系字段再限制（否则跨院系带班或转专业后学生会看不到自己的数据）。
        if ("ADMIN".equals(role) || "COUNSELOR".equals(role) || "STUDENT".equals(role)) {
            return null;
        }
        return u.getDeptId();
    }""", "ScopeHelper")
wr(p, s)

# ---------- StudentService ----------
p = BASE + r"\service\StudentService.java"
s = rd(p)
s = rep(s, """        u.setMustChangePassword(1);
        u.setStatus(1);
        userRepository.save(u);
        s.setUserId(u.getId());""",
"""        u.setMustChangePassword(1);
        u.setStatus(1);
        // 账号所属院系 = 学籍所在班级的专业院系
        if (s.getClassInfo() != null && s.getClassInfo().getMajor() != null
                && s.getClassInfo().getMajor().getDept() != null) {
            u.setDeptId(s.getClassInfo().getMajor().getDept().getId());
        }
        userRepository.save(u);
        s.setUserId(u.getId());""", "openAccount dept")
s = rep(s, """        apply(s, req);
        studentRepository.save(s);
        return toRow(s, classInfoRepository.findById(req.classId()).orElseThrow());""",
"""        apply(s, req);
        studentRepository.save(s);
        // 学籍换了班级（甚至换了院系）时，登录账号的所属院系跟着更新
        if (s.getUserId() != null && s.getClassInfo() != null && s.getClassInfo().getMajor() != null
                && s.getClassInfo().getMajor().getDept() != null) {
            final Long deptId = s.getClassInfo().getMajor().getDept().getId();
            userRepository.findById(s.getUserId()).ifPresent(u -> {
                if (u.getDeptId() == null || !u.getDeptId().equals(deptId)) {
                    u.setDeptId(deptId);
                    userRepository.save(u);
                }
            });
        }
        return toRow(s, classInfoRepository.findById(req.classId()).orElseThrow());""", "StudentService update dept")
wr(p, s)

# ---------- TeacherService ----------
p = BASE + r"\service\TeacherService.java"
s = rd(p)
s = rep(s, """        user.setMustChangePassword(1);
        user.setTeacherId(t.getId());
        user.setStatus(1);
        userRepository.save(user);""",
"""        user.setMustChangePassword(1);
        user.setTeacherId(t.getId());
        user.setStatus(1);
        // 账号所属院系跟随教师档案
        user.setDeptId(t.getDeptId());
        userRepository.save(user);""", "TeacherService.create user dept")
s = rep(s, """        for (Long classId : keep) {
            com.yunorange.edu.domain.ClassInfo ci = classInfoRepository.findById(classId)
                    .orElseThrow(() -> new BusinessException(404, "班级不存在：" + classId));
            com.yunorange.edu.domain.ClassAdvisor existing = classAdvisorRepository.findByClassId(ci.getId()).orElse(null);
            if (existing == null) {
                com.yunorange.edu.domain.ClassAdvisor ca = new com.yunorange.edu.domain.ClassAdvisor();
                ca.setClassId(ci.getId());
                ca.setTeacherId(teacherId);
                classAdvisorRepository.save(ca);
            } else if (!teacherId.equals(existing.getTeacherId())) {
                existing.setTeacherId(teacherId);
                classAdvisorRepository.save(existing);
            }
        }
        classAdvisorRepository.flush();
    }""",
"""        java.util.Set<Long> depts = new java.util.HashSet<>();
        for (Long classId : keep) {
            com.yunorange.edu.domain.ClassInfo ci = classInfoRepository.findById(classId)
                    .orElseThrow(() -> new BusinessException(404, "班级不存在：" + classId));
            if (ci.getMajor() != null && ci.getMajor().getDept() != null) {
                depts.add(ci.getMajor().getDept().getId());
            }
            com.yunorange.edu.domain.ClassAdvisor existing = classAdvisorRepository.findByClassId(ci.getId()).orElse(null);
            if (existing == null) {
                com.yunorange.edu.domain.ClassAdvisor ca = new com.yunorange.edu.domain.ClassAdvisor();
                ca.setClassId(ci.getId());
                ca.setTeacherId(teacherId);
                classAdvisorRepository.save(ca);
            } else if (!teacherId.equals(existing.getTeacherId())) {
                existing.setTeacherId(teacherId);
                classAdvisorRepository.save(existing);
            }
        }
        classAdvisorRepository.flush();
        // 辅导员只带一个院系的班级时，院系跟随班级（跨院系带班则不强行指定）
        if (depts.size() == 1) {
            Long deptId = depts.iterator().next();
            t.setDeptId(deptId);
            teacherRepository.save(t);
            com.yunorange.edu.domain.SysUser account = userRepository.findByTeacherId(teacherId).orElse(null);
            if (account != null) {
                account.setDeptId(deptId);
                userRepository.save(account);
            }
        }
    }""", "TeacherService.assignClasses dept")
wr(p, s)

# ---------- UserService ----------
p = BASE + r"\service\UserService.java"
s = rd(p)
s = rep(s, """    private final com.yunorange.edu.repository.ClassInfoRepository classInfoRepository;""",
"""    private final com.yunorange.edu.repository.ClassInfoRepository classInfoRepository;
    private final com.yunorange.edu.repository.TeacherRepository teacherRepository;""", "UserService 字段")
s = rep(s, """                       com.yunorange.edu.repository.ClassAdvisorRepository advisorRepository,
                       com.yunorange.edu.repository.ClassInfoRepository classInfoRepository) {""",
"""                       com.yunorange.edu.repository.ClassAdvisorRepository advisorRepository,
                       com.yunorange.edu.repository.ClassInfoRepository classInfoRepository,
                       com.yunorange.edu.repository.TeacherRepository teacherRepository) {""", "UserService 构造")
s = rep(s, """        this.classInfoRepository = classInfoRepository;
    }""",
"""        this.classInfoRepository = classInfoRepository;
        this.teacherRepository = teacherRepository;
    }""", "UserService 赋值")
s = rep(s, """        for (Long classId : keep) {
            com.yunorange.edu.domain.ClassInfo ci = classInfoRepository.findById(classId)
                    .orElseThrow(() -> new BusinessException(404, "班级不存在：" + classId));
            com.yunorange.edu.domain.ClassAdvisor existing = advisorRepository.findByClassId(ci.getId()).orElse(null);
            if (existing == null) {
                com.yunorange.edu.domain.ClassAdvisor ca = new com.yunorange.edu.domain.ClassAdvisor();
                ca.setClassId(ci.getId());
                ca.setTeacherId(teacherId);
                advisorRepository.save(ca);
            } else if (!teacherId.equals(existing.getTeacherId())) {
                existing.setTeacherId(teacherId);
                advisorRepository.save(existing);
            }
        }
        advisorRepository.flush();
    }""",
"""        java.util.Set<Long> depts = new java.util.HashSet<>();
        for (Long classId : keep) {
            com.yunorange.edu.domain.ClassInfo ci = classInfoRepository.findById(classId)
                    .orElseThrow(() -> new BusinessException(404, "班级不存在：" + classId));
            if (ci.getMajor() != null && ci.getMajor().getDept() != null) {
                depts.add(ci.getMajor().getDept().getId());
            }
            com.yunorange.edu.domain.ClassAdvisor existing = advisorRepository.findByClassId(ci.getId()).orElse(null);
            if (existing == null) {
                com.yunorange.edu.domain.ClassAdvisor ca = new com.yunorange.edu.domain.ClassAdvisor();
                ca.setClassId(ci.getId());
                ca.setTeacherId(teacherId);
                advisorRepository.save(ca);
            } else if (!teacherId.equals(existing.getTeacherId())) {
                existing.setTeacherId(teacherId);
                advisorRepository.save(existing);
            }
        }
        advisorRepository.flush();
        // 辅导员只带一个院系的班级时，登录账号与教师档案的院系跟随班级
        if (depts.size() == 1) {
            Long deptId = depts.iterator().next();
            u.setDeptId(deptId);
            userRepository.save(u);
            teacherRepository.findById(teacherId).ifPresent(t -> {
                t.setDeptId(deptId);
                teacherRepository.save(t);
            });
        }
    }""", "UserService.assignClasses dept")
wr(p, s)

# ---------- 迁移脚本 ----------
wr(r"D:\JavaClass\Final_Project\sql\11_upgrade_v10.sql", """-- =====================================================================
-- 云橙教务 · v10 升级脚本（按常理补齐学生 / 辅导员 / 任课老师的所属院系）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 11_upgrade_v10.sql
-- =====================================================================
USE edu_affairs;
SET NAMES utf8mb4;

-- 1) 学生登录账号：院系 = 所在班级所属专业院系
UPDATE sys_user u
JOIN student s ON s.user_id = u.id
JOIN class_info ci ON ci.id = s.class_id
JOIN major m ON m.id = ci.major_id
SET u.dept_id = m.dept_id
WHERE u.role_code = 'STUDENT';

-- 2) 辅导员：院系 = 所管理班级所属专业院系（同步教师档案）
UPDATE teacher t
JOIN (
  SELECT ca.teacher_id AS teacher_id, MIN(m.dept_id) AS dept_id
  FROM class_advisor ca
  JOIN class_info ci ON ci.id = ca.class_id
  JOIN major m ON m.id = ci.major_id
  GROUP BY ca.teacher_id
) x ON x.teacher_id = t.id
SET t.dept_id = x.dept_id
WHERE t.type = 'COUNSELOR';

-- 3) 辅导员登录账号与教师档案一致
UPDATE sys_user u
JOIN teacher t ON t.id = u.teacher_id
SET u.dept_id = t.dept_id
WHERE u.role_code = 'COUNSELOR';

-- 4) 任课老师登录账号：院系 = 教师档案院系
UPDATE sys_user u
JOIN teacher t ON t.id = u.teacher_id
SET u.dept_id = t.dept_id
WHERE u.role_code = 'TEACHER';
""")

io.open(r"D:\JavaClass\Final_Project\tools\_patch_dept_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
