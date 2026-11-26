package com.yunorange.edu.service;

import com.yunorange.edu.domain.ClassInfo;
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
 * <p>设计取舍：KPI 卡片里的计数用 COUNT 查询；只有「需要按维度分组」的图表才把数据取回内存聚合。
 * 演示数据只有 120 个学生、962 条成绩，内存聚合完全够用；
 * 如果数据量上万，把 grouping 换成数据库 GROUP BY 即可（代码里已标注位置）。</p>
 */
@Service
public class DashboardService {

    private final StudentRepository studentRepository;
    private final ClassInfoRepository classInfoRepository;
    private final StudentStatusChangeRepository changeRepository;
    private final ScoreRepository scoreRepository;
    private final GraduationAuditRepository auditRepository;
    private final WarningRecordRepository warningRepository;

    public DashboardService(StudentRepository studentRepository, ClassInfoRepository classInfoRepository,
                            StudentStatusChangeRepository changeRepository, ScoreRepository scoreRepository,
                            GraduationAuditRepository auditRepository, WarningRecordRepository warningRepository) {
        this.studentRepository = studentRepository;
        this.classInfoRepository = classInfoRepository;
        this.changeRepository = changeRepository;
        this.scoreRepository = scoreRepository;
        this.auditRepository = auditRepository;
        this.warningRepository = warningRepository;
    }

    @Transactional(readOnly = true)
    public Dtos.DashboardData summary() {
        List<Student> students = studentRepository.findAll();
        Map<Long, ClassInfo> classMap = new HashMap<>();
        for (ClassInfo c : classInfoRepository.findAllWithMajor()) {
            classMap.put(c.getId(), c);
        }

        // ---------- 1. 学籍状态分布 ----------
        Map<String, Integer> statusCount = new LinkedHashMap<>();
        for (String s : List.of("在读", "休学", "转专业", "退学", "毕业")) {
            statusCount.put(s, 0);
        }
        for (Student s : students) {
            statusCount.merge(s.getStatus(), 1, Integer::sum);
        }
        List<Dtos.NameValue> statusDist = statusCount.entrySet().stream()
                .filter(e -> e.getValue() > 0)
                .map(e -> new Dtos.NameValue(e.getKey(), e.getValue()))
                .toList();

        // ---------- 2. 各专业在籍人数 ----------
        Map<String, Integer> majorCount = new LinkedHashMap<>();
        for (Student s : students) {
            ClassInfo c = classMap.get(s.getClassInfo().getId());
            if (c != null) {
                majorCount.merge(c.getMajor().getMajorName(), 1, Integer::sum);
            }
        }
        List<Dtos.NameValue> majorDist = majorCount.entrySet().stream()
                .map(e -> new Dtos.NameValue(e.getKey(), e.getValue()))
                .toList();

        // ---------- 3. 近半年异动趋势（按申请月份分组） ----------
        Map<YearMonth, Integer> monthCount = new TreeMap<>();
        for (StudentStatusChange c : changeRepository.findAll()) {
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

        // ---------- 4. 成绩分布（5 个分数段，直接在数据库 count） ----------
        List<Dtos.NameValue> scoreDist = List.of(
                new Dtos.NameValue("0-59", scoreRepository.countByTotalScoreLessThan(60)),
                new Dtos.NameValue("60-69", scoreRepository.countByTotalScoreBetween(60, 69.99)),
                new Dtos.NameValue("70-79", scoreRepository.countByTotalScoreBetween(70, 79.99)),
                new Dtos.NameValue("80-89", scoreRepository.countByTotalScoreBetween(80, 89.99)),
                new Dtos.NameValue("90-100", scoreRepository.countByTotalScoreGreaterThanEqual(90))
        );

        // ---------- 5. 年级分布（KPI 用） ----------
        Map<String, Integer> gradeCount = new TreeMap<>();
        for (Student s : students) {
            gradeCount.merge(s.getEnrollYear() + "级", 1, Integer::sum);
        }
        List<Dtos.NameValue> gradeDist = gradeCount.entrySet().stream()
                .map(e -> new Dtos.NameValue(e.getKey(), e.getValue()))
                .toList();

        // ---------- 6. 绩点与毕业审核 ----------
        double avgGpa = 0;
        List<Object[]> gpaRows = scoreRepository.aggregateGpa();
        if (!gpaRows.isEmpty() && gpaRows.get(0) != null) {
            Object[] row = gpaRows.get(0);
            double weighted = ((Number) row[0]).doubleValue();
            double creditSum = ((Number) row[1]).doubleValue();
            avgGpa = creditSum > 0 ? CreditService.round2(weighted / creditSum) : 0;
        }
        long pass = auditRepository.countByResult("PASS");
        long fail = auditRepository.countByResult("FAIL");
        long audited = pass + fail;
        double passRate = audited > 0 ? CreditService.round2(pass * 100.0 / audited) : 0;

        return new Dtos.DashboardData(
                students.size(),
                statusCount.getOrDefault("在读", 0),
                statusCount.getOrDefault("休学", 0),
                statusCount.getOrDefault("转专业", 0),
                changeRepository.countByStatus("PENDING"),
                warningRepository.countByStatus("未处理"),
                pass, fail, passRate, avgGpa,
                statusDist, trend, scoreDist, majorDist, gradeDist);
    }
}
