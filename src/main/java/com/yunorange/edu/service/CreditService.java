package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.domain.*;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.PlanCourseRepository;
import com.yunorange.edu.repository.ScoreRepository;
import com.yunorange.edu.repository.StudentRepository;
import com.yunorange.edu.repository.TrainingPlanRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.*;

/**
 * 学分与绩点计算 —— 全系统唯一的口径来源。
 *
 * <p>规则（与需求说明书 3.3 节 SCR-04 一致）：</p>
 * <ul>
 *   <li>单科绩点：及格（≥60）时 =（总评 − 50）/ 10，不及格记 0；</li>
 *   <li>GPA：Σ(绩点 × 学分) / Σ学分，统计范围是「已出成绩的课程」；</li>
 *   <li>已修学分：只统计及格课程，同一门课多次考试取最高分（重修不重复计学分）。</li>
 * </ul>
 *
 * <p>把这些规则集中在一个类里，是为了避免「前端算一套、后端算一套」导致数字对不上——
 * 这是学生项目里最常见、也最容易被答辩老师问住的问题。</p>
 */
@Service
public class CreditService {

    private final StudentRepository studentRepository;
    private final TrainingPlanRepository planRepository;
    private final PlanCourseRepository planCourseRepository;
    private final ScoreRepository scoreRepository;

    public CreditService(StudentRepository studentRepository, TrainingPlanRepository planRepository,
                         PlanCourseRepository planCourseRepository, ScoreRepository scoreRepository) {
        this.studentRepository = studentRepository;
        this.planRepository = planRepository;
        this.planCourseRepository = planCourseRepository;
        this.scoreRepository = scoreRepository;
    }

    /** 计算某个学生的学分进度（对应 API-07） */
    @Transactional(readOnly = true)
    public Dtos.CreditSummary summary(Long studentId) {
        Student student = studentRepository.findById(studentId)
                .orElseThrow(() -> new BusinessException("学生不存在：" + studentId));

        ClassInfo clazz = student.getClassInfo();
        Long majorId = clazz.getMajor().getId();
        String majorName = clazz.getMajor().getMajorName();

        TrainingPlan plan = planRepository.findByMajor_IdAndGrade(majorId, student.getEnrollYear()).orElse(null);
        List<PlanCourse> planCourses = plan == null
                ? List.of()
                : planCourseRepository.findByPlanIdWithCourse(plan.getId());

        // 同一门课可能有正考/补考多条记录，取最高分作为该课程的有效成绩
        Map<Long, Score> bestByCourse = new HashMap<>();
        for (Score s : scoreRepository.findByStudentIdWithCoursePublished(studentId)) {
            bestByCourse.merge(s.getCourse().getId(), s,
                    (a, b) -> b.getTotalScore() > a.getTotalScore() ? b : a);
        }

        List<Dtos.CourseScoreRow> rows = new ArrayList<>();
        double earned = 0, earnedRequired = 0, earnedElective = 0;
        double weighted = 0, creditSum = 0;
        Set<Long> usedCourses = new HashSet<>();

        for (PlanCourse pc : planCourses) {
            Course course = pc.getCourse();
            Score score = bestByCourse.get(course.getId());
            usedCourses.add(course.getId());
            boolean pass = score != null && score.getIsPass() != null && score.getIsPass() == 1;

            if (pass) {
                earned += course.getCredit();
                if ("必修".equals(pc.getCourseType())) {
                    earnedRequired += course.getCredit();
                } else {
                    earnedElective += course.getCredit();
                }
            }
            if (score != null) {
                weighted += score.getGradePoint() * course.getCredit();
                creditSum += course.getCredit();
            }
            rows.add(new Dtos.CourseScoreRow(course.getCourseNo(), course.getCourseName(), course.getCredit(),
                    pc.getCourseType(), score == null ? null : score.getTotalScore(),
                    score == null ? null : score.getGradePoint(), score == null ? null : pass,
                    score == null ? null : score.getSemester(), score == null ? null : score.getExamType()));
        }

        // 方案之外的成绩（转专业前修读等）也列出来，便于学生核对
        for (Score s : bestByCourse.values()) {
            if (usedCourses.contains(s.getCourse().getId())) {
                continue;
            }
            Course course = s.getCourse();
            boolean pass = s.getIsPass() != null && s.getIsPass() == 1;
            if (pass) {
                earned += course.getCredit();
            }
            weighted += s.getGradePoint() * course.getCredit();
            creditSum += course.getCredit();
            rows.add(new Dtos.CourseScoreRow(course.getCourseNo(), course.getCourseName(), course.getCredit(),
                    course.getCourseType(), s.getTotalScore(), s.getGradePoint(), pass,
                    s.getSemester(), s.getExamType()));
        }

        double requiredCredit = plan == null ? 0 : plan.getTotalCredit().doubleValue();
        double requiredRequired = plan == null ? 0 : plan.getRequiredCredit().doubleValue();
        double requiredElective = plan == null ? 0 : plan.getElectiveCredit().doubleValue();
        double gpa = creditSum > 0 ? round2(weighted / creditSum) : 0;
        double percent = requiredCredit > 0 ? Math.min(100, round2(earned / requiredCredit * 100)) : 0;

        return new Dtos.CreditSummary(student.getId(), student.getName(), majorName, student.getEnrollYear(),
                round2(earned), requiredCredit, round2(earnedRequired), requiredRequired,
                percent, gpa, rows);
    }

    /** GPA 只保留两位小数，避免前端出现 3.4666666 这种数字 */
    public static double round2(double v) {
        return Math.round(v * 100) / 100.0;
    }
}
