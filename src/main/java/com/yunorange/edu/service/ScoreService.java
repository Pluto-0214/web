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
 *   <li>院系教务 / 系统管理员可看全部。</li>
 * </ul>
 */
@Service
public class ScoreService {

    private final ScoreRepository scoreRepository;
    private final CourseTeacherRepository courseTeacherRepository;
    private final CourseRepository courseRepository;
    private final TeacherService teacherService;
    private final CurrentUser currentUser;
    private final com.yunorange.edu.repository.ScoreChangeLogRepository changeLogRepository;
    private final com.yunorange.edu.repository.StudentRepository studentRepository;
    private final ScopeHelper scopeHelper;
    private final NotificationService notificationService;
    private final com.yunorange.edu.repository.SysUserRepository userRepository;
    private final com.yunorange.edu.repository.TrainingPlanRepository planRepository;
    private final com.yunorange.edu.repository.PlanCourseRepository planCourseRepository;

    public ScoreService(ScoreRepository scoreRepository,
                        CourseTeacherRepository courseTeacherRepository,
                        CourseRepository courseRepository,
                        TeacherService teacherService,
                        CurrentUser currentUser,
                        com.yunorange.edu.repository.ScoreChangeLogRepository changeLogRepository,
                        com.yunorange.edu.repository.StudentRepository studentRepository,
                        ScopeHelper scopeHelper,
                        NotificationService notificationService,
                        com.yunorange.edu.repository.SysUserRepository userRepository,
                        com.yunorange.edu.repository.TrainingPlanRepository planRepository,
                        com.yunorange.edu.repository.PlanCourseRepository planCourseRepository) {
        this.scoreRepository = scoreRepository;
        this.courseTeacherRepository = courseTeacherRepository;
        this.courseRepository = courseRepository;
        this.teacherService = teacherService;
        this.currentUser = currentUser;
        this.changeLogRepository = changeLogRepository;
        this.studentRepository = studentRepository;
        this.scopeHelper = scopeHelper;
        this.notificationService = notificationService;
        this.userRepository = userRepository;
        this.planRepository = planRepository;
        this.planCourseRepository = planCourseRepository;
    }

    /**
     * 该学生专业培养方案内的课程 id 集合。
     * 只有培养方案内的课程才是该学生要修读的课程；未修读的课程老师端不应有成绩录入。
     */
    private java.util.Set<Long> planCourseIds(com.yunorange.edu.domain.Student s) {
        if (s == null || s.getClassInfo() == null || s.getClassInfo().getMajor() == null) {
            return java.util.Set.of();
        }
        com.yunorange.edu.domain.TrainingPlan plan = planRepository
                .findByMajor_IdAndGrade(s.getClassInfo().getMajor().getId(), s.getEnrollYear()).orElse(null);
        if (plan == null) {
            return java.util.Set.of();
        }
        return planCourseRepository.findByPlanIdWithCourse(plan.getId()).stream()
                .map(pc -> pc.getCourse().getId())
                .collect(java.util.stream.Collectors.toSet());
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
        // 只列出有学生修读的课程（至少被一个培养方案收录）：没人修的课程不提供录分
        java.util.Set<Long> plannedCourseIds = new java.util.HashSet<>(planCourseRepository.findDistinctCourseIds());
        List<Dtos.Option> options = new ArrayList<>();
        for (Long id : courseIds) {
            Course c = courses.get(id);
            if (c != null && plannedCourseIds.contains(id)) {
                options.add(new Dtos.Option(c.getId(), c.getCourseName(), null));
            }
        }
        return options;
    }

    /** 某课程可选的学生学号：只含培养方案内修读该课程的学生（不含姓名，保护隐私） */
    @Transactional(readOnly = true)
    public List<String> courseStudentNos(Long courseId) {
        checkMyCourse(courseId);
        java.util.Map<String, java.util.Set<Long>> planCache = new java.util.HashMap<>();
        return studentRepository.findAll().stream()
                .filter(s -> {
                    if (s.getClassInfo() == null || s.getClassInfo().getMajor() == null) {
                        return false;
                    }
                    String key = s.getClassInfo().getMajor().getId() + ":" + s.getEnrollYear();
                    return planCache.computeIfAbsent(key, k -> planCourseIds(s)).contains(courseId);
                })
                .map(com.yunorange.edu.domain.Student::getStudentNo)
                .sorted()
                .toList();
    }

    /** 任课老师：某门课的录分表（只有学号与分数） */
    @Transactional(readOnly = true)
    public List<Dtos.ScoreEntryRow> entryRows(Long courseId) {
        checkMyCourse(courseId);
        java.util.Map<Long, java.util.Set<Long>> planCache = new java.util.HashMap<>();
        // 只列出培养方案包含该课程的学生（其余学生未修读这门课，不应有成绩录入）
        return scoreRepository.findByCourseIdWithStudent(courseId).stream()
                .filter(s -> planCache.computeIfAbsent(s.getStudent().getId(), k -> planCourseIds(s.getStudent()))
                        .contains(courseId))
                .map(s -> new Dtos.ScoreEntryRow(s.getId(), courseId, s.getCourse().getCourseName(),
                        s.getStudent().getStudentNo(), s.getSemester(),
                        s.getTotalScore(), s.getGradePoint(), s.getIsPass(), s.getPublished()))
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
        if (!planCourseIds(s.getStudent()).contains(s.getCourse().getId())) {
            throw new BusinessException(409, "该学生未修读本课程（不在其专业培养方案内），不能录入成绩");
        }

        double old = s.getTotalScore();
        double rounded = CreditService.round2(totalScore);
        boolean pass = rounded >= 60;
        s.setTotalScore(rounded);
        s.setGradePoint(pass ? CreditService.round2((rounded - 50) / 10.0) : 0);
        s.setIsPass(pass ? 1 : 0);
        // 改分后必须先重新发布，学生端与结算口径才会看到
        s.setPublished(0);
        s.setPublishedAt(null);
        scoreRepository.save(s);

        // 留痕：只有分数真的变了才记，避免「点一次保存就多一条」
        if (Math.abs(old - rounded) > 0.001) {
            log(s, "UPDATE", old, rounded);
        }

        return new Dtos.ScoreEntryRow(s.getId(), s.getCourse().getId(), s.getCourse().getCourseName(),
                s.getStudent().getStudentNo(), s.getSemester(), s.getTotalScore(), s.getGradePoint(),
                s.getIsPass(), s.getPublished());
    }

    /** 新增成绩行（转专业补修、重修等没有原始记录时） */
    @Transactional
    public Dtos.ScoreEntryRow createScore(Dtos.ScoreCreateRequest req) {
        if (req == null || req.courseId() == null || !StringUtils.hasText(req.studentNo())) {
            throw new BusinessException("请选择课程并填写学号");
        }
        if (req.totalScore() == null || req.totalScore() < 0 || req.totalScore() > 100) {
            throw new BusinessException("成绩必须在 0~100 之间");
        }
        checkMyCourse(req.courseId());
        String semester = StringUtils.hasText(req.semester()) ? req.semester().trim() : "2025-2026-1";
        var student = studentRepository.findByStudentNo(req.studentNo().trim())
                .orElseThrow(() -> new BusinessException("学号不存在：" + req.studentNo()));
        var course = courseRepository.findById(req.courseId())
                .orElseThrow(() -> new BusinessException("课程不存在：" + req.courseId()));
        if (!planCourseIds(student).contains(course.getId())) {
            throw new BusinessException(409, "该学生未修读本课程（不在其专业培养方案内），不能录入成绩");
        }
        String examType = StringUtils.hasText(req.examType()) ? req.examType() : "正考";
        if (scoreRepository.existsByStudent_IdAndCourse_IdAndSemesterAndExamType(
                student.getId(), course.getId(), semester, examType)) {
            throw new BusinessException(409, "该学生在该学期已有这门课的" + examType + "成绩，请直接修改原记录");
        }

        Score s = new Score();
        s.setStudent(student);
        s.setCourse(course);
        s.setSemester(semester);
        double rounded = CreditService.round2(req.totalScore());
        boolean pass = rounded >= 60;
        s.setTotalScore(rounded);
        s.setGradePoint(pass ? CreditService.round2((rounded - 50) / 10.0) : 0);
        s.setIsPass(pass ? 1 : 0);
        s.setExamType(examType);
        s.setPublished(0);
        scoreRepository.save(s);
        log(s, "CREATE", null, rounded);

        return new Dtos.ScoreEntryRow(s.getId(), course.getId(), course.getCourseName(),
                student.getStudentNo(), semester, s.getTotalScore(), s.getGradePoint(), s.getIsPass(),
                s.getPublished());
    }

    /** 删除成绩行（只删自己课程的） */
    @Transactional
    public void deleteScore(Long scoreId) {
        Score s = scoreRepository.findById(scoreId)
                .orElseThrow(() -> new BusinessException("成绩记录不存在：" + scoreId));
        checkMyCourse(s.getCourse().getId());
        log(s, "DELETE", s.getTotalScore(), null);
        scoreRepository.delete(s);
    }

    /**
     * 批量发布 / 取消发布：按课程 + 学期，只有教务与管理员可以操作。
     * 未发布期间学生端（我的学籍 / 成绩单）看不到，学分、GPA、预警、毕业预审也不计入。
     */
    @Transactional
    public int publish(Long courseId, String semester, Boolean published) {
        if (!currentUser.isAdminOrAffairs()) {
            throw new BusinessException(403, "只有院系教务或管理员可以发布成绩");
        }
        if (courseId == null || !StringUtils.hasText(semester)) {
            throw new BusinessException("请选择课程与学期");
        }
        int flag = Boolean.TRUE.equals(published) ? 1 : 0;
        String sem = semester.trim();

        // 发布前先找出本次会从「未发布」变成「已发布」的成绩：
        // 通常是任课老师改分（改分会把该行置为未发布）后由院系教务重新发布的那条。
        // 同一学生同一课程若有多轮未发布成绩，通知里取最高分，一条通知即可。
        java.util.Map<Long, Score> toNotify = new java.util.LinkedHashMap<>();
        if (flag == 1) {
            for (Score sc : scoreRepository.findBySemesterAndPublished(sem, 0)) {
                if (sc.getCourse() == null || !courseId.equals(sc.getCourse().getId()) || sc.getStudent() == null) {
                    continue;
                }
                toNotify.merge(sc.getStudent().getId(), sc,
                        (a, b) -> b.getTotalScore() > a.getTotalScore() ? b : a);
            }
        }

        int updated = scoreRepository.updatePublished(courseId, sem, flag);

        if (flag == 1 && !toNotify.isEmpty()) {
            for (Score sc : toNotify.values()) {
                com.yunorange.edu.domain.Student st = sc.getStudent();
                Long studentUserId = st.getUserId();
                if (studentUserId == null) {
                    studentUserId = userRepository.findByUsername(st.getStudentNo())
                            .map(u -> u.getId()).orElse(null);
                }
                if (studentUserId == null) {
                    continue;
                }
                notificationService.scorePublished(studentUserId, sc.getCourse().getCourseName(), sem,
                        "总评 " + sc.getTotalScore() + " 分（" + sc.getExamType() + "），绩点 " + sc.getGradePoint(),
                        courseId);
            }
        }
        return updated;
    }

    /** 发布单条成绩（只有少量未发布成绩时，在成绩列表行内直接发布） */
    @Transactional
    public Dtos.ScoreEntryRow publishOne(Long scoreId) {
        if (!currentUser.isAdminOrAffairs()) {
            throw new BusinessException(403, "只有院系教务或管理员可以发布成绩");
        }
        Score s = scoreRepository.findById(scoreId)
                .orElseThrow(() -> new BusinessException("成绩记录不存在：" + scoreId));
        if (s.getPublished() != null && s.getPublished() == 1) {
            throw new BusinessException(409, "这条成绩已经是已发布状态");
        }
        s.setPublished(1);
        s.setPublishedAt(java.time.LocalDateTime.now());
        scoreRepository.save(s);
        com.yunorange.edu.domain.Student st = s.getStudent();
        Long studentUserId = st.getUserId();
        if (studentUserId == null) {
            studentUserId = userRepository.findByUsername(st.getStudentNo()).map(u -> u.getId()).orElse(null);
        }
        if (studentUserId != null) {
            notificationService.scorePublished(studentUserId, s.getCourse().getCourseName(), s.getSemester(),
                    "总评 " + s.getTotalScore() + " 分（" + s.getExamType() + "），绩点 " + s.getGradePoint(),
                    s.getCourse().getId());
        }
        return new Dtos.ScoreEntryRow(s.getId(), s.getCourse().getId(), s.getCourse().getCourseName(),
                st.getStudentNo(), s.getSemester(), s.getTotalScore(), s.getGradePoint(), s.getIsPass(),
                s.getPublished());
    }

    /** 某条成绩的修改记录 */
    @Transactional(readOnly = true)
    public java.util.List<Dtos.ScoreLogRow> logs(Long scoreId) {
        Score s = scoreRepository.findById(scoreId)
                .orElseThrow(() -> new BusinessException("成绩记录不存在：" + scoreId));
        checkMyCourse(s.getCourse().getId());
        return changeLogRepository.findByScoreIdOrderByCreatedAtDesc(scoreId).stream()
                .map(l -> new Dtos.ScoreLogRow(l.getId(), l.getScoreId(), l.getStudentNo(), l.getCourseName(),
                        l.getSemester(), l.getOldScore(), l.getNewScore(), l.getAction(), l.getOperator(),
                        l.getCreatedAt() == null ? null : TIME_FMT.format(l.getCreatedAt())))
                .toList();
    }

    private static final java.time.format.DateTimeFormatter TIME_FMT =
            java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");

    private void log(Score s, String action, Double oldScore, Double newScore) {
        com.yunorange.edu.domain.SysUser op = currentUser.get();
        var l = new com.yunorange.edu.domain.ScoreChangeLog();
        l.setScoreId(s.getId());
        l.setStudentNo(s.getStudent().getStudentNo());
        l.setCourseName(s.getCourse().getCourseName());
        l.setSemester(s.getSemester());
        l.setOldScore(oldScore);
        l.setNewScore(newScore);
        l.setAction(action);
        l.setOperator(op.getRealName());
        l.setOperatorId(op.getId());
        changeLogRepository.save(l);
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
        final Long deptScope = scopeHelper.deptId();

        Specification<Score> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (deptScope != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), deptScope));
            }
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
                        s.getTotalScore(), s.getGradePoint(), s.getIsPass(), s.getPublished()))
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
