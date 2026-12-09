package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.domain.Course;
import com.yunorange.edu.domain.CourseTeacher;
import com.yunorange.edu.domain.Score;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.CourseRepository;
import com.yunorange.edu.repository.CourseTeacherRepository;
import com.yunorange.edu.repository.ScoreRepository;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 成绩服务（对应功能 SCR-01 成绩录入、SCR-03 成绩查看）。
 *
 * <p>数据范围是这里的重点：</p>
 * <ul>
 *   <li>任课老师只能看到并修改<b>自己所教课程</b>的成绩，返回字段只有学号与分数——
 *       看不到姓名、班级、电话，满足「不能查看具体学生信息」；</li>
 *   <li>辅导员只能看<b>本班</b>学生成绩，且能看到姓名与班级；</li>
 *   <li>教务管理员 / 系统管理员可看全部。</li>
 * </ul>
 */
@Service
public class ScoreService {

    private final ScoreRepository scoreRepository;
    private final CourseTeacherRepository courseTeacherRepository;
    private final CourseRepository courseRepository;
    private final TeacherService teacherService;
    private final CurrentUser currentUser;

    public ScoreService(ScoreRepository scoreRepository,
                        CourseTeacherRepository courseTeacherRepository,
                        CourseRepository courseRepository,
                        TeacherService teacherService,
                        CurrentUser currentUser) {
        this.scoreRepository = scoreRepository;
        this.courseTeacherRepository = courseTeacherRepository;
        this.courseRepository = courseRepository;
        this.teacherService = teacherService;
        this.currentUser = currentUser;
    }

    /** 任课老师的课程下拉 */
    @Transactional(readOnly = true)
    public List<Dtos.Option> myCourses() {
        Long teacherId = currentUser.teacherId();
        List<Long> courseIds = teacherService.courseIdsOfTeacher(teacherId);
        if (courseIds.isEmpty()) {
            return List.of();
        }
        Map<Long, Course> courses = courseRepository.findAllById(courseIds).stream()
                .collect(Collectors.toMap(Course::getId, c -> c));
        List<Dtos.Option> options = new ArrayList<>();
        for (Long id : courseIds) {
            Course c = courses.get(id);
            if (c != null) {
                options.add(new Dtos.Option(c.getId(), c.getCourseName(), null));
            }
        }
        return options;
    }

    /** 任课老师：某门课的录分表（只有学号与分数） */
    @Transactional(readOnly = true)
    public List<Dtos.ScoreEntryRow> entryRows(Long courseId) {
        checkMyCourse(courseId);
        return scoreRepository.findByCourseIdWithStudent(courseId).stream()
                .map(s -> new Dtos.ScoreEntryRow(s.getId(), courseId, s.getCourse().getCourseName(),
                        s.getStudent().getStudentNo(), s.getSemester(),
                        s.getTotalScore(), s.getGradePoint(), s.getIsPass()))
                .toList();
    }

    /** 保存单条成绩：绩点与是否通过与全系统同一口径重算 */
    @Transactional
    public Dtos.ScoreEntryRow saveScore(Long scoreId, Double totalScore) {
        if (totalScore == null || totalScore < 0 || totalScore > 100) {
            throw new BusinessException("成绩必须在 0~100 之间");
        }
        Score s = scoreRepository.findById(scoreId)
                .orElseThrow(() -> new BusinessException("成绩记录不存在：" + scoreId));
        checkMyCourse(s.getCourse().getId());

        double rounded = CreditService.round2(totalScore);
        boolean pass = rounded >= 60;
        s.setTotalScore(rounded);
        s.setGradePoint(pass ? CreditService.round2((rounded - 50) / 10.0) : 0);
        s.setIsPass(pass ? 1 : 0);
        scoreRepository.save(s);

        return new Dtos.ScoreEntryRow(s.getId(), s.getCourse().getId(), s.getCourse().getCourseName(),
                s.getStudent().getStudentNo(), s.getSemester(), s.getTotalScore(), s.getGradePoint(), s.getIsPass());
    }

    /** 辅导员 / 教务：按条件分页查看成绩（带姓名与班级） */
    @Transactional(readOnly = true)
    public PageResult<Dtos.ScoreViewRow> page(int page, int size, String keyword, Long classId, Long courseId) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        String role = currentUser.role();
        List<Long> scopeClassIds = null;
        if ("COUNSELOR".equals(role)) {
            scopeClassIds = teacherService.classIdsOfTeacher(currentUser.teacherId());
            if (scopeClassIds.isEmpty()) {
                return PageResult.of(List.of(), 0, safePage, safeSize);
            }
        }
        final List<Long> classes = scopeClassIds;

        Specification<Score> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (StringUtils.hasText(keyword)) {
                String like = "%" + keyword.trim() + "%";
                ps.add(cb.or(
                        cb.like(root.get("student").get("name"), like),
                        cb.like(root.get("student").get("studentNo"), like)));
            }
            if (classId != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("id"), classId));
            }
            if (courseId != null) {
                ps.add(cb.equal(root.get("course").get("id"), courseId));
            }
            if (classes != null) {
                ps.add(root.get("student").get("classInfo").get("id").in(classes));
            }
            return cb.and(ps.toArray(new Predicate[0]));
        };

        Pageable pageable = PageRequest.of(safePage - 1, safeSize, Sort.by("student.studentNo"));
        Page<Score> data = scoreRepository.findAll(spec, pageable);
        List<Dtos.ScoreViewRow> rows = data.getContent().stream()
                .map(s -> new Dtos.ScoreViewRow(s.getId(),
                        s.getStudent().getStudentNo(), s.getStudent().getName(),
                        s.getStudent().getClassInfo() == null ? "" : s.getStudent().getClassInfo().getClassName(),
                        s.getCourse().getCourseNo(), s.getCourse().getCourseName(), s.getSemester(),
                        s.getTotalScore(), s.getGradePoint(), s.getIsPass()))
                .toList();
        return PageResult.of(rows, data.getTotalElements(), safePage, safeSize);
    }

    /** 校验「这门课是不是我教的」 */
    private void checkMyCourse(Long courseId) {
        if (courseId == null) {
            throw new BusinessException("请选择课程");
        }
        if (currentUser.isAdminOrAffairs()) {
            return;
        }
        Long teacherId = currentUser.teacherId();
        boolean mine = courseTeacherRepository.findByCourseId(courseId)
                .map(CourseTeacher::getTeacherId)
                .map(id -> id.equals(teacherId))
                .orElse(false);
        if (!mine) {
            throw new BusinessException(403, "只能录入自己所教课程的成绩");
        }
    }
}
