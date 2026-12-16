# -*- coding: utf-8 -*-
"""辅导员分工：管理员在用户管理里分配辅导员管理班级；新增「我的信息」页；辅导员数据只显示本班。"""
import io

BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu"
FRONT = r"D:\JavaClass\Final_Project\frontend\src"
LOG = []


def rd(path):
    return io.open(path, encoding="utf-8").read()


def wr(path, s):
    io.open(path, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ============================================================ Dtos
p = BASE + r"\dto\Dtos.java"
s = rd(p)
s = rep(s, """    public record UserRow(Long id, String username, String realName, String roleCode, String roleName,
                          Integer status, Integer failCount, String lockUntil, String createdAt,
                          Long deptId, String deptName) {
    }""",
"""    public record UserRow(Long id, String username, String realName, String roleCode, String roleName,
                          Integer status, Integer failCount, String lockUntil, String createdAt,
                          Long deptId, String deptName, String classNames) {
    }

    /** 辅导员管理班级分配行 */
    public record CounselorClassRow(Long id, String className, String majorName, String deptName,
                                    Integer grade, Integer studentCount, Boolean managed) {
    }

    /** 分配辅导员管理班级 */
    public record ClassAssignRequest(java.util.List<Long> classIds) {
    }

    /** 我的信息：管理班级 */
    public record ProfileClassRow(Long id, String className, String majorName, String deptName,
                                  Integer grade, Integer studentCount) {
    }

    /** 我的信息：任教课程 */
    public record ProfileCourseRow(Long id, String courseNo, String courseName, Double credit) {
    }

    /** 我的信息：当前登录人的身份与归属 */
    public record ProfileInfo(String username, String realName, String roleCode, String roleName,
                              String deptName, String teacherNo, String teacherType, String title,
                              String phone, String studentNo, String className, String majorName,
                              java.util.List<ProfileClassRow> classes,
                              java.util.List<ProfileCourseRow> courses) {
    }""", "Dtos UserRow/辅导员/Profile")
wr(p, s)

# ============================================================ UserService
p = BASE + r"\service\UserService.java"
s = rd(p)
s = rep(s, """    private final CurrentUser currentUser;

    public UserService(SysUserRepository userRepository, PasswordEncoder passwordEncoder,
                       PermissionService permissionService,
                       com.yunorange.edu.repository.DepartmentRepository departmentRepository,
                       com.yunorange.edu.repository.StudentRepository studentRepository,
                       CurrentUser currentUser) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.permissionService = permissionService;
        this.departmentRepository = departmentRepository;
        this.studentRepository = studentRepository;
        this.currentUser = currentUser;
    }""",
"""    private final CurrentUser currentUser;
    private final com.yunorange.edu.repository.ClassAdvisorRepository advisorRepository;
    private final com.yunorange.edu.repository.ClassInfoRepository classInfoRepository;

    public UserService(SysUserRepository userRepository, PasswordEncoder passwordEncoder,
                       PermissionService permissionService,
                       com.yunorange.edu.repository.DepartmentRepository departmentRepository,
                       com.yunorange.edu.repository.StudentRepository studentRepository,
                       CurrentUser currentUser,
                       com.yunorange.edu.repository.ClassAdvisorRepository advisorRepository,
                       com.yunorange.edu.repository.ClassInfoRepository classInfoRepository) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.permissionService = permissionService;
        this.departmentRepository = departmentRepository;
        this.studentRepository = studentRepository;
        this.currentUser = currentUser;
        this.advisorRepository = advisorRepository;
        this.classInfoRepository = classInfoRepository;
    }""", "UserService 构造")

s = rep(s, """            user.setRoleCode(req.roleCode());
        }""",
"""            user.setRoleCode(req.roleCode());
            // 角色改成非辅导员时，解除该账号（教师档案）的班级分配，避免班级挂在已不当辅导员的人名下
            if (!"COUNSELOR".equals(user.getRoleCode()) && user.getTeacherId() != null) {
                for (com.yunorange.edu.domain.ClassAdvisor ca : advisorRepository.findByTeacherId(user.getTeacherId())) {
                    advisorRepository.delete(ca);
                }
                advisorRepository.flush();
            }
        }""", "UserService update 清班级")

s = rep(s, """    private SysUser get(Long id) {
        return userRepository.findById(id)
                .orElseThrow(() -> new BusinessException("账号不存在：" + id));
    }""",
"""    /* ==================== 辅导员管理班级 ==================== */

    /** 全部班级 + 当前账号是否管理（管理员分配班级用） */
    @Transactional(readOnly = true)
    public List<Dtos.CounselorClassRow> counselorClasses(Long userId) {
        SysUser u = get(userId);
        requireCounselor(u);
        List<Long> managed = advisorRepository.findByTeacherId(u.getTeacherId()).stream()
                .map(com.yunorange.edu.domain.ClassAdvisor::getClassId).toList();
        java.util.Map<Long, Long> counts = new java.util.HashMap<>();
        for (com.yunorange.edu.domain.Student st : studentRepository.findAll()) {
            if (st.getClassInfo() != null) {
                counts.merge(st.getClassInfo().getId(), 1L, Long::sum);
            }
        }
        return classInfoRepository.findAllWithMajor().stream().map(c -> new Dtos.CounselorClassRow(
                c.getId(), c.getClassName(), c.getMajor().getMajorName(), c.getMajor().getDept().getDeptName(),
                c.getGrade(), counts.getOrDefault(c.getId(), 0L).intValue(), managed.contains(c.getId()))).toList();
    }

    /** 保存辅导员管理的班级：一个班级只保留一位辅导员，未勾选的班级解除本账号的管理 */
    @Transactional
    public void assignClasses(Long userId, Dtos.ClassAssignRequest req) {
        SysUser u = get(userId);
        requireCounselor(u);
        Long teacherId = u.getTeacherId();
        List<Long> keep = req == null || req.classIds() == null ? List.of()
                : req.classIds().stream().filter(java.util.Objects::nonNull).distinct().toList();
        for (com.yunorange.edu.domain.ClassAdvisor ca : advisorRepository.findByTeacherId(teacherId)) {
            if (!keep.contains(ca.getClassId())) {
                advisorRepository.delete(ca);
            }
        }
        advisorRepository.flush();
        for (Long classId : keep) {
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
    }

    private void requireCounselor(SysUser u) {
        if (!"COUNSELOR".equals(u.getRoleCode())) {
            throw new BusinessException(409, "只有角色为辅导员的账号才能分配管理班级");
        }
        if (u.getTeacherId() == null) {
            throw new BusinessException(409, "该账号没有关联教师档案，无法分配班级；请先在「教师管理」中创建辅导员");
        }
    }

    private SysUser get(Long id) {
        return userRepository.findById(id)
                .orElseThrow(() -> new BusinessException("账号不存在：" + id));
    }""", "UserService 管理班级方法")

s = rep(s, """        return new Dtos.UserRow(u.getId(), u.getUsername(), u.getRealName(), u.getRoleCode(),
                permissionService.roleName(u.getRoleCode()), u.getStatus(), u.getFailCount(),
                u.getLockUntil() == null ? null : TIME_FMT.format(u.getLockUntil()),
                u.getCreatedAt() == null ? null : TIME_FMT.format(u.getCreatedAt()),
                u.getDeptId(), deptName);
    }
}""",
"""        return new Dtos.UserRow(u.getId(), u.getUsername(), u.getRealName(), u.getRoleCode(),
                permissionService.roleName(u.getRoleCode()), u.getStatus(), u.getFailCount(),
                u.getLockUntil() == null ? null : TIME_FMT.format(u.getLockUntil()),
                u.getCreatedAt() == null ? null : TIME_FMT.format(u.getCreatedAt()),
                u.getDeptId(), deptName, classNames(u));
    }

    /** 辅导员账号显示其管理班级，其它角色为空 */
    private String classNames(SysUser u) {
        if (!"COUNSELOR".equals(u.getRoleCode()) || u.getTeacherId() == null) {
            return "";
        }
        List<Long> ids = advisorRepository.findByTeacherId(u.getTeacherId()).stream()
                .map(com.yunorange.edu.domain.ClassAdvisor::getClassId).toList();
        if (ids.isEmpty()) {
            return "";
        }
        return classInfoRepository.findAllWithMajor().stream()
                .filter(c -> ids.contains(c.getId()))
                .map(com.yunorange.edu.domain.ClassInfo::getClassName)
                .collect(java.util.stream.Collectors.joining("、"));
    }
}""", "UserService toRow classNames")
wr(p, s)

# ============================================================ UserController
p = BASE + r"\web\UserController.java"
s = rd(p)
s = rep(s, """    @PostMapping("/{id}/reset-password")""",
"""    @GetMapping("/{id}/counselor-classes")
    @PreAuthorize("hasAuthority('user:manage')")
    @Operation(summary = "辅导员管理班级：全部班级与勾选状态")
    public ApiResponse<java.util.List<Dtos.CounselorClassRow>> counselorClasses(@PathVariable Long id) {
        return ApiResponse.ok(userService.counselorClasses(id));
    }

    @PutMapping("/{id}/counselor-classes")
    @PreAuthorize("hasAuthority('user:manage')")
    @Operation(summary = "保存辅导员管理班级", description = "一个班级只保留一位辅导员；未勾选的班级解除本账号管理")
    public ApiResponse<Void> assignClasses(@PathVariable Long id, @RequestBody Dtos.ClassAssignRequest req) {
        userService.assignClasses(id, req);
        return ApiResponse.ok("管理班级已更新", null);
    }

    @PostMapping("/{id}/reset-password")""", "UserController 管理班级接口")
wr(p, s)

# ============================================================ OpLog
p = BASE + r"\common\OpLogAspect.java"
s = rd(p)
s = rep(s, """            Map.entry("GraduationController.manualAudit", "毕业资格手动审核"),""",
"""            Map.entry("GraduationController.manualAudit", "毕业资格手动审核"),
            Map.entry("UserController.assignClasses", "分配辅导员管理班级"),""", "OpLog 分配班级")
wr(p, s)

# ============================================================ WarningService 范围
p = BASE + r"\service\WarningService.java"
s = rd(p)
s = rep(s, """    private final SettingService settingService;
    private final ScopeHelper scopeHelper;""",
"""    private final SettingService settingService;
    private final ScopeHelper scopeHelper;
    private final CurrentUser currentUser;""", "WarningService 字段")
s = rep(s, """                          SettingService settingService, ScopeHelper scopeHelper) {""",
"""                          SettingService settingService, ScopeHelper scopeHelper,
                          CurrentUser currentUser) {""", "WarningService 构造")
s = rep(s, """        this.scopeHelper = scopeHelper;
    }""",
"""        this.scopeHelper = scopeHelper;
        this.currentUser = currentUser;
    }""", "WarningService 赋值")
s = rep(s, """        final Long deptScope = scopeHelper.deptId();
        Specification<WarningRecord> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (deptScope != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), deptScope));
            }""",
"""        final Long deptScope = scopeHelper.deptId();
        // 辅导员只看自己管理班级的预警
        List<Long> classScope = null;
        if ("COUNSELOR".equals(currentUser.role())) {
            classScope = teacherService.classIdsOfTeacher(currentUser.teacherId());
            if (classScope.isEmpty()) {
                return PageResult.of(List.of(), 0, safePage, safeSize);
            }
        }
        final List<Long> classes = classScope;
        Specification<WarningRecord> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (deptScope != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), deptScope));
            }
            if (classes != null) {
                ps.add(root.get("student").get("classInfo").get("id").in(classes));
            }""", "WarningService page 辅导员范围")
wr(p, s)

# ============================================================ DashboardService 重写
wr(BASE + r"\service\DashboardService.java", r'''package com.yunorange.edu.service;

import com.yunorange.edu.domain.ClassInfo;
import com.yunorange.edu.domain.GraduationAudit;
import com.yunorange.edu.domain.Score;
import com.yunorange.edu.domain.Student;
import com.yunorange.edu.domain.StudentStatusChange;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.*;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.YearMonth;
import java.util.*;

/**
 * 驾驶舱统计服务（对应 RPT-01）。
 *
 * <p>数据范围：辅导员只统计自己管理班级（class_advisor）的学生、异动、成绩、预警与毕业审核；
 * 管理员 / 教务统计全校。演示数据只有 120 个学生、约 1000 条成绩，内存聚合足够；
 * 数据量变大时可换成数据库 GROUP BY。</p>
 */
@Service
public class DashboardService {

    private final StudentRepository studentRepository;
    private final ClassInfoRepository classInfoRepository;
    private final StudentStatusChangeRepository changeRepository;
    private final ScoreRepository scoreRepository;
    private final GraduationAuditRepository auditRepository;
    private final WarningRecordRepository warningRepository;
    private final CurrentUser currentUser;
    private final TeacherService teacherService;

    public DashboardService(StudentRepository studentRepository, ClassInfoRepository classInfoRepository,
                            StudentStatusChangeRepository changeRepository, ScoreRepository scoreRepository,
                            GraduationAuditRepository auditRepository, WarningRecordRepository warningRepository,
                            CurrentUser currentUser, TeacherService teacherService) {
        this.studentRepository = studentRepository;
        this.classInfoRepository = classInfoRepository;
        this.changeRepository = changeRepository;
        this.scoreRepository = scoreRepository;
        this.auditRepository = auditRepository;
        this.warningRepository = warningRepository;
        this.currentUser = currentUser;
        this.teacherService = teacherService;
    }

    @Transactional(readOnly = true)
    public Dtos.DashboardData summary() {
        // ---------- 0. 数据范围：辅导员只看自己带的班 ----------
        Set<Long> classScope = null;
        if ("COUNSELOR".equals(currentUser.role())) {
            classScope = new HashSet<>(teacherService.classIdsOfTeacher(currentUser.teacherId()));
        }
        final Set<Long> classSet = classScope;

        List<Student> students = studentRepository.findAll().stream()
                .filter(s -> classSet == null || (s.getClassInfo() != null && classSet.contains(s.getClassInfo().getId())))
                .toList();
        Set<Long> studentIds = students.stream().map(Student::getId).collect(java.util.stream.Collectors.toSet());

        Map<Long, ClassInfo> classMap = new HashMap<>();
        for (ClassInfo c : classInfoRepository.findAllWithMajor()) {
            classMap.put(c.getId(), c);
        }

        // ---------- 1. 学籍状态分布 ----------
        Map<String, Integer> statusCount = new LinkedHashMap<>();
        for (String st : List.of("在读", "休学", "转专业", "退学", "毕业")) {
            statusCount.put(st, 0);
        }
        for (Student s : students) {
            statusCount.merge(s.getStatus() == null ? "在读" : s.getStatus(), 1, Integer::sum);
        }
        List<Dtos.NameValue> statusDist = statusCount.entrySet().stream()
                .filter(e -> e.getValue() > 0)
                .map(e -> new Dtos.NameValue(e.getKey(), e.getValue()))
                .toList();

        // ---------- 2. 各专业在籍人数 ----------
        Map<String, Integer> majorCount = new LinkedHashMap<>();
        for (Student s : students) {
            ClassInfo c = s.getClassInfo() == null ? null : classMap.get(s.getClassInfo().getId());
            if (c != null) {
                majorCount.merge(c.getMajor().getMajorName(), 1, Integer::sum);
            }
        }
        List<Dtos.NameValue> majorDist = majorCount.entrySet().stream()
                .map(e -> new Dtos.NameValue(e.getKey(), e.getValue()))
                .toList();

        // ---------- 3. 异动趋势与待审核数 ----------
        List<StudentStatusChange> changes = changeRepository.findAll().stream()
                .filter(c -> classSet == null || (c.getStudent() != null && studentIds.contains(c.getStudent().getId())))
                .toList();
        long pendingChanges = changes.stream()
                .filter(c -> "PENDING_TEACHER".equals(c.getStatus()) || "PENDING_AFFAIRS".equals(c.getStatus()))
                .count();
        Map<YearMonth, Integer> monthCount = new TreeMap<>();
        for (StudentStatusChange c : changes) {
            if (c.getApplyTime() != null) {
                monthCount.merge(YearMonth.from(c.getApplyTime()), 1, Integer::sum);
            }
        }
        List<Dtos.NameValue> trend = new ArrayList<>();
        int idx = 0;
        for (Map.Entry<YearMonth, Integer> e : monthCount.entrySet()) {
            trend.add(new Dtos.NameValue(e.getKey().getMonthValue() + "月", e.getValue()));
            if (++idx >= 8) {
                break;
            }
        }

        // ---------- 4. 成绩分布、平均绩点 ----------
        List<Score> scores = scoreRepository.findAll().stream()
                .filter(sc -> classSet == null || (sc.getStudent() != null && studentIds.contains(sc.getStudent().getId())))
                .toList();
        int[] bands = new int[5];
        double weighted = 0, creditSum = 0;
        for (Score sc : scores) {
            double total = sc.getTotalScore();
            if (total < 60) bands[0]++;
            else if (total < 70) bands[1]++;
            else if (total < 80) bands[2]++;
            else if (total < 90) bands[3]++;
            else bands[4]++;
            double credit = sc.getCourse() == null ? 0 : sc.getCourse().getCredit();
            weighted += sc.getGradePoint() * credit;
            creditSum += credit;
        }
        List<Dtos.NameValue> scoreDist = List.of(
                new Dtos.NameValue("0-59", bands[0]),
                new Dtos.NameValue("60-69", bands[1]),
                new Dtos.NameValue("70-79", bands[2]),
                new Dtos.NameValue("80-89", bands[3]),
                new Dtos.NameValue("90-100", bands[4])
        );
        double avgGpa = creditSum > 0 ? CreditService.round2(weighted / creditSum) : 0;

        // ---------- 5. 年级分布 ----------
        Map<String, Integer> gradeCount = new TreeMap<>();
        for (Student s : students) {
            gradeCount.merge(s.getEnrollYear() + "级", 1, Integer::sum);
        }
        List<Dtos.NameValue> gradeDist = gradeCount.entrySet().stream()
                .map(e -> new Dtos.NameValue(e.getKey(), e.getValue()))
                .toList();

        // ---------- 6. 毕业审核与待处理预警 ----------
        List<GraduationAudit> audits = auditRepository.findAll().stream()
                .filter(a -> classSet == null || (a.getStudent() != null && studentIds.contains(a.getStudent().getId())))
                .toList();
        long pass = audits.stream().filter(a -> "PASS".equals(a.getResult())).count();
        long fail = audits.stream().filter(a -> "FAIL".equals(a.getResult())).count();
        long audited = pass + fail;
        double passRate = audited > 0 ? CreditService.round2(pass * 100.0 / audited) : 0;
        long warningOpen = warningRepository.findAll().stream()
                .filter(w -> classSet == null || (w.getStudent() != null && studentIds.contains(w.getStudent().getId())))
                .filter(w -> "未处理".equals(w.getStatus()))
                .count();

        return new Dtos.DashboardData(
                students.size(),
                statusCount.getOrDefault("在读", 0),
                statusCount.getOrDefault("休学", 0),
                statusCount.getOrDefault("转专业", 0),
                pendingChanges,
                warningOpen,
                pass, fail, passRate, avgGpa,
                statusDist, trend, scoreDist, majorDist, gradeDist);
    }
}
''')

# ============================================================ 前端 api
p = FRONT + r"\api\index.js"
s = rd(p)
s = rep(s, """  remove: (id) => http.delete(`/users/${id}`),""",
"""  remove: (id) => http.delete(`/users/${id}`),
  classes: (id) => http.get(`/users/${id}/counselor-classes`),
  saveClasses: (id, classIds) => http.put(`/users/${id}/counselor-classes`, { classIds }),""", "api user classes")
s += """
/** 我的信息 */
export const profileApi = {
  me: () => http.get('/profile/me')
}
"""
wr(p, s)

# ============================================================ UsersView
p = FRONT + r"\views\UsersView.vue"
s = rd(p)
s = rep(s, """        <el-table-column label="状态" width="100">""",
"""        <el-table-column label="管理班级" min-width="170">
          <template #default="{ row }">
            <span v-if="row.roleCode === 'COUNSELOR'">{{ row.classNames || '未分配' }}</span>
            <span v-else class="tiny">—</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">""", "UsersView 管理班级列")

s = rep(s, """        <el-table-column label="操作" width="210" fixed="right">""",
"""        <el-table-column label="操作" width="290" fixed="right">""", "UsersView 操作列宽")

s = rep(s, """            <el-button v-if="row.lockUntil" link @click="unlock(row)">解锁</el-button>""",
"""            <el-button v-if="row.roleCode === 'COUNSELOR'" link type="warning" @click="openClasses(row)">管理班级</el-button>
            <el-button v-if="row.lockUntil" link @click="unlock(row)">解锁</el-button>""", "UsersView 管理班级按钮")

s = rep(s, """    <ImportDialog v-model="importVisible" type="users" @done="search" />""",
"""    <el-dialog v-model="classVisible" title="分配管理班级" width="580px">
      <p class="tiny" style="margin-bottom: 10px">
        为辅导员「{{ classUser?.realName }}（{{ classUser?.username }}）」分配管理班级；一个班级只能有一位辅导员，保存后立即生效。
      </p>
      <el-checkbox-group v-model="classChecked">
        <div v-for="c in allClasses" :key="c.id" style="margin-bottom: 6px">
          <el-checkbox :label="c.id">
            {{ c.className }}（{{ c.majorName }} · {{ c.grade }}级，{{ c.studentCount }} 人）
            <span v-if="c.managed" class="tiny">· 当前已管理</span>
          </el-checkbox>
        </div>
      </el-checkbox-group>
      <template #footer>
        <el-button @click="classVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveClasses">保存</el-button>
      </template>
    </el-dialog>

    <ImportDialog v-model="importVisible" type="users" @done="search" />""", "UsersView 班级弹窗")

s = rep(s, """const form = reactive({ username: '', realName: '', roleCode: 'AFFAIRS', deptId: null })""",
"""const form = reactive({ username: '', realName: '', roleCode: 'AFFAIRS', deptId: null })
const classVisible = ref(false)
const classUser = ref(null)
const allClasses = ref([])
const classChecked = ref([])

async function openClasses(row) {
  classUser.value = row
  allClasses.value = []
  classChecked.value = []
  classVisible.value = true
  const list = await userApi.classes(row.id)
  allClasses.value = list
  classChecked.value = list.filter((c) => c.managed).map((c) => c.id)
}

async function saveClasses() {
  saving.value = true
  try {
    await userApi.saveClasses(classUser.value.id, classChecked.value)
    ElMessage.success('管理班级已更新')
    classVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}""", "UsersView 班级脚本")
wr(p, s)

# ============================================================ ProfileView
wr(FRONT + r"\views\ProfileView.vue", r'''<template>
  <div v-if="me">
    <div class="card panel">
      <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 16px">
        <div style="width: 52px; height: 52px; border-radius: 16px; background: linear-gradient(140deg, #4d8bf7, #1b52c4); color: #fff; display: grid; place-items: center; font-size: 20px; font-weight: 700">
          {{ me.realName?.slice(0, 1) }}
        </div>
        <div>
          <h2 style="margin: 0">{{ me.realName }} <span class="tiny">（{{ me.username }}）</span></h2>
          <div class="tiny" style="margin-top: 4px">{{ me.roleName }} · {{ me.deptName || '未设置所属院系' }}</div>
        </div>
        <el-tag style="margin-left: auto" effect="light" round>{{ me.roleName }}</el-tag>
      </div>
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="账号">{{ me.username }}</el-descriptions-item>
        <el-descriptions-item label="角色">{{ me.roleName }}（{{ me.roleCode }}）</el-descriptions-item>
        <el-descriptions-item label="所属院系">{{ me.deptName || '—' }}</el-descriptions-item>
        <el-descriptions-item v-if="me.teacherNo" label="工号">{{ me.teacherNo }}</el-descriptions-item>
        <el-descriptions-item v-if="me.teacherType" label="教师类型">
          {{ me.teacherType === 'COUNSELOR' ? '辅导员' : '任课老师' }}
        </el-descriptions-item>
        <el-descriptions-item v-if="me.title" label="职称">{{ me.title }}</el-descriptions-item>
        <el-descriptions-item v-if="me.phone" label="联系电话">{{ me.phone }}</el-descriptions-item>
        <el-descriptions-item v-if="me.studentNo" label="学号">{{ me.studentNo }}</el-descriptions-item>
        <el-descriptions-item v-if="me.className" label="班级">{{ me.className }}</el-descriptions-item>
        <el-descriptions-item v-if="me.majorName" label="专业">{{ me.majorName }}</el-descriptions-item>
      </el-descriptions>
    </div>

    <div v-if="me.roleCode === 'COUNSELOR'" class="card panel" style="margin-top: 14px">
      <div class="panel-head">
        <h3 style="margin: 0">我管理的班级</h3>
        <span class="tiny" style="margin-left: auto">辅导员只能查看与管理这些班级的学生、异动、预警与成绩；调整班级请联系管理员在「用户管理 → 管理班级」中分配</span>
      </div>
      <el-empty v-if="!me.classes.length" description="尚未分配管理班级，请联系管理员" :image-size="60" />
      <el-table v-else :data="me.classes" stripe>
        <el-table-column prop="className" label="班级" width="140" />
        <el-table-column prop="majorName" label="专业" min-width="160" />
        <el-table-column prop="deptName" label="院系" min-width="180" />
        <el-table-column label="年级" width="80"><template #default="{ row }">{{ row.grade }} 级</template></el-table-column>
        <el-table-column label="学生人数" width="100"><template #default="{ row }">{{ row.studentCount }} 人</template></el-table-column>
      </el-table>
      <div style="margin-top: 10px">
        <el-button link type="primary" @click="router.push({ name: 'students' })">前往「学籍档案」查看本班学生</el-button>
      </div>
    </div>

    <div v-if="me.roleCode === 'TEACHER'" class="card panel" style="margin-top: 14px">
      <div class="panel-head"><h3 style="margin: 0">我任教的课程</h3></div>
      <el-empty v-if="!me.courses.length" description="尚未分配任教课程" :image-size="60" />
      <el-table v-else :data="me.courses" stripe>
        <el-table-column prop="courseNo" label="课程编号" width="120" />
        <el-table-column prop="courseName" label="课程名称" min-width="180" />
        <el-table-column label="学分" width="90"><template #default="{ row }">{{ row.credit }}</template></el-table-column>
      </el-table>
    </div>

    <div v-if="me.roleCode === 'STUDENT'" class="card panel" style="margin-top: 14px">
      <div class="panel-head"><h3 style="margin: 0">我的学籍</h3></div>
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="学号">{{ me.studentNo }}</el-descriptions-item>
        <el-descriptions-item label="班级">{{ me.className }}</el-descriptions-item>
        <el-descriptions-item label="专业">{{ me.majorName }}</el-descriptions-item>
      </el-descriptions>
      <div style="margin-top: 12px">
        <el-button link type="primary" @click="router.push({ name: 'mine' })">前往「我的学籍」查看完整档案</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { profileApi } from '../api'

const router = useRouter()
const me = ref(null)

onMounted(async () => {
  me.value = await profileApi.me()
})
</script>
''')

# ============================================================ router / nav / SPA
p = FRONT + r"\router\index.js"
s = rd(p)
s = rep(s, """      { path: 'mine', name: 'mine',""",
"""      { path: 'profile', name: 'profile', component: () => import('../views/ProfileView.vue'), meta: { title: '我的信息', sub: '个人身份与所管理的班级', perm: null } },
      { path: 'mine', name: 'mine',""", "router profile")
wr(p, s)

p = FRONT + r"\layouts\MainLayout.vue"
s = rd(p)
s = rep(s, "'notices', 'my-graduation', 'mine']", "'notices', 'my-graduation', 'mine', 'profile']", "nav profile")
wr(p, s)

p = BASE + r"\web\SpaController.java"
s = rd(p)
s = rep(s, '"/my-graduation", "/notices", "/mine", "/about", "/forbidden"',
        '"/my-graduation", "/notices", "/mine", "/profile", "/about", "/forbidden"', "SpaController profile")
wr(p, s)

io.open(r"D:\JavaClass\Final_Project\tools\_patch_counselor_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
