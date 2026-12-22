package com.yunorange.edu.service;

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
 * 院系教务只统计本院的同类数据；管理员 / 院系教务统计全校。演示数据只有 120 个学生、约 1000 条成绩，
 * 内存聚合足够；数据量变大时可换成数据库 GROUP BY。</p>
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
    private final ScopeHelper scopeHelper;

    public DashboardService(StudentRepository studentRepository, ClassInfoRepository classInfoRepository,
                            StudentStatusChangeRepository changeRepository, ScoreRepository scoreRepository,
                            GraduationAuditRepository auditRepository, WarningRecordRepository warningRepository,
                            CurrentUser currentUser, TeacherService teacherService, ScopeHelper scopeHelper) {
        this.studentRepository = studentRepository;
        this.classInfoRepository = classInfoRepository;
        this.changeRepository = changeRepository;
        this.scoreRepository = scoreRepository;
        this.auditRepository = auditRepository;
        this.warningRepository = warningRepository;
        this.currentUser = currentUser;
        this.teacherService = teacherService;
        this.scopeHelper = scopeHelper;
    }

    @Transactional(readOnly = true)
    public Dtos.DashboardData summary() {
        // ---------- 0. 数据范围：辅导员只看自己带的班；院系教务只看本院 ----------
        Set<Long> classScope = null;
        if ("COUNSELOR".equals(currentUser.role())) {
            classScope = new HashSet<>(teacherService.classIdsOfTeacher(currentUser.teacherId()));
        }
        final Set<Long> classSet = classScope;

        Map<Long, ClassInfo> classMap = new HashMap<>();
        for (ClassInfo c : classInfoRepository.findAllWithMajor()) {
            classMap.put(c.getId(), c);
        }

        // 院系教务账号所属院系（ADMIN/COUNSELOR/STUDENT 返回 null，不限制）
        final Long deptScope = scopeHelper.deptId();
        final Map<Long, ClassInfo> classLookup = classMap;
        List<Student> students = studentRepository.findAll().stream()
                .filter(s -> {
                    Long classId = s.getClassInfo() == null ? null : s.getClassInfo().getId();
                    if (classSet != null && (classId == null || !classSet.contains(classId))) {
                        return false;
                    }
                    if (deptScope != null) {
                        ClassInfo c = classId == null ? null : classLookup.get(classId);
                        if (c == null || c.getMajor() == null || c.getMajor().getDept() == null
                                || !deptScope.equals(c.getMajor().getDept().getId())) {
                            return false;
                        }
                    }
                    return true;
                })
                .toList();
        Set<Long> studentIds = students.stream().map(Student::getId).collect(java.util.stream.Collectors.toSet());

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
                .filter(c -> c.getStudent() != null && studentIds.contains(c.getStudent().getId()))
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
                .filter(sc -> sc.getStudent() != null && studentIds.contains(sc.getStudent().getId()))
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
                .filter(a -> a.getStudent() != null && studentIds.contains(a.getStudent().getId()))
                .toList();
        long pass = audits.stream().filter(a -> "PASS".equals(a.getResult())).count();
        long fail = audits.stream().filter(a -> "FAIL".equals(a.getResult())).count();
        long audited = pass + fail;
        double passRate = audited > 0 ? CreditService.round2(pass * 100.0 / audited) : 0;
        long warningOpen = warningRepository.findAll().stream()
                .filter(w -> w.getStudent() != null && studentIds.contains(w.getStudent().getId()))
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
