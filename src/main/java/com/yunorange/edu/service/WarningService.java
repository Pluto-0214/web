package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.domain.Score;
import com.yunorange.edu.domain.Student;
import com.yunorange.edu.domain.WarningRecord;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.ScoreRepository;
import com.yunorange.edu.repository.StudentRepository;
import com.yunorange.edu.repository.WarningRecordRepository;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 学业预警服务（对应 GRD-03）。
 *
 * <p>两类预警的判定规则：</p>
 * <ul>
 *   <li><b>成绩预警</b>：同一学期挂科 ≥ 2 门；</li>
 *   <li><b>学分预警</b>：已修学分比培养方案要求落后 ≥ 10 学分。</li>
 * </ul>
 *
 * <p>做法是「先删后插」：每次生成都先清掉该学期的旧预警再重算，
 * 保证同一份数据反复点「生成」不会刷出重复记录（幂等）。</p>
 */
@Service
public class WarningService {

    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");


    private final WarningRecordRepository warningRepository;
    private final ScoreRepository scoreRepository;
    private final StudentRepository studentRepository;
    private final CreditService creditService;
    private final TeacherService teacherService;
    private final NotificationService notificationService;
    private final com.yunorange.edu.repository.SysUserRepository userRepository;
    private final SettingService settingService;
    private final ScopeHelper scopeHelper;
    private final CurrentUser currentUser;

    public WarningService(WarningRecordRepository warningRepository, ScoreRepository scoreRepository,
                          StudentRepository studentRepository, CreditService creditService,
                          TeacherService teacherService, NotificationService notificationService,
                          com.yunorange.edu.repository.SysUserRepository userRepository,
                          SettingService settingService, ScopeHelper scopeHelper,
                          CurrentUser currentUser) {
        this.warningRepository = warningRepository;
        this.scoreRepository = scoreRepository;
        this.studentRepository = studentRepository;
        this.creditService = creditService;
        this.teacherService = teacherService;
        this.notificationService = notificationService;
        this.userRepository = userRepository;
        this.settingService = settingService;
        this.scopeHelper = scopeHelper;
        this.currentUser = currentUser;
    }

    /** 预警落库后同时给学生和辅导员推一条站内通知 */
    private void notifyWarning(com.yunorange.edu.domain.WarningRecord w) {
        com.yunorange.edu.domain.Student s = w.getStudent();
        Long studentUserId = s.getUserId() != null
                ? s.getUserId()
                : userRepository.findByUsername(s.getStudentNo())
                    .map(com.yunorange.edu.domain.SysUser::getId).orElse(null);
        Long classId = s.getClassInfo() == null ? null : s.getClassInfo().getId();
        Long counselorUserId = classId == null ? null : teacherService.counselorUserIdOfClass(classId);
        notificationService.warning(s.getName(), w.getWarningType() + "：" + w.getDetail(), w.getId(),
                studentUserId, counselorUserId);
    }

    /** 生成指定学期的预警，返回新增条数 */
    @Transactional
    public int generate(String semester) {
        if (!StringUtils.hasText(semester)) {
            throw new BusinessException("请选择要生成预警的学期");
        }
        warningRepository.deleteBySemester(semester);

        int created = 0;

        // ---------- 规则一：同 semester 挂科 ≥ 阈值，一门课多轮成绩取最高 ----------
        int failThreshold = settingService.intValue(SettingService.WARN_FAIL_COUNT, 2);
        Map<String, Score> bestPerCourse = new HashMap<>();
        for (Score s : scoreRepository.findBySemesterAndPublished(semester, 1)) {
            String key = s.getStudent().getId() + "-" + s.getCourse().getId();
            bestPerCourse.merge(key, s, (a, b) -> b.getTotalScore() > a.getTotalScore() ? b : a);
        }
        Map<Long, Integer> failCount = new HashMap<>();
        Map<Long, Student> studentRef = new HashMap<>();
        for (Score s : bestPerCourse.values()) {
            if (s.getIsPass() != null && s.getIsPass() == 0) {
                Long sid = s.getStudent().getId();
                failCount.merge(sid, 1, Integer::sum);
                studentRef.put(sid, s.getStudent());
            }
        }
        for (Map.Entry<Long, Integer> e : failCount.entrySet()) {
            if (e.getValue() >= failThreshold) {
                WarningRecord w = new WarningRecord();
                w.setStudent(studentRef.get(e.getKey()));
                w.setSemester(semester);
                w.setWarningType("成绩预警");
                w.setDetail("该学期有 " + e.getValue() + " 门课程未通过，请及时参加补考或重修");
                warningRepository.save(w);
                notifyWarning(w);
                created++;
            }
        }

        // ---------- 规则二：学分进度落后 ≥ 阈值 ----------
        double creditGap = settingService.doubleValue(SettingService.WARN_CREDIT_GAP, 10);
        for (Student s : studentRepository.findAll()) {
            Dtos.CreditSummary cs = creditService.summary(s.getId());
            if (cs.requiredCredit() > 0 && cs.requiredCredit() - cs.earnedCredit() >= creditGap) {
                WarningRecord w = new WarningRecord();
                w.setStudent(s);
                w.setSemester(semester);
                w.setWarningType("学分预警");
                w.setDetail("已修 " + cs.earnedCredit() + " 学分，方案要求 " + cs.requiredCredit()
                        + " 学分，进度落后 " + CreditService.round2(cs.requiredCredit() - cs.earnedCredit()) + " 学分");
                warningRepository.save(w);
                notifyWarning(w);
                created++;
            }
        }
        return created;
    }

    @Transactional(readOnly = true)
    public PageResult<Dtos.WarningRow> page(int page, int size, String status, String type) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        final Long deptScope = scopeHelper.deptId();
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
            }
            if (StringUtils.hasText(status)) {
                ps.add(cb.equal(root.get("status"), status));
            }
            if (StringUtils.hasText(type)) {
                ps.add(cb.equal(root.get("warningType"), type));
            }
            return cb.and(ps.toArray(new Predicate[0]));
        };

        Page<WarningRecord> data = warningRepository.findAll(spec,
                PageRequest.of(safePage - 1, safeSize, Sort.by(Sort.Direction.DESC, "createdAt")));

        List<Dtos.WarningRow> rows = data.getContent().stream().map(w -> new Dtos.WarningRow(
                w.getId(), w.getStudent().getId(), w.getStudent().getStudentNo(), w.getStudent().getName(),
                w.getStudent().getClassInfo() == null ? "" : w.getStudent().getClassInfo().getClassName(),
                w.getSemester(), w.getWarningType(), w.getDetail(), w.getStatus(),
                w.getHandledBy(),
                w.getHandledAt() == null ? null : TIME_FMT.format(w.getHandledAt()),
                w.getHandleNote(),
                w.getCreatedAt() == null ? null : TIME_FMT.format(w.getCreatedAt()))).toList();

        return PageResult.of(rows, data.getTotalElements(), safePage, safeSize);
    }

    /** 处理预警：记录处理人、处理时间与处理说明 */
    @Transactional
    public void handle(Long id, String operator, String note) {
        WarningRecord w = warningRepository.findById(id)
                .orElseThrow(() -> new BusinessException("预警记录不存在：" + id));
        if ("已处理".equals(w.getStatus())) {
            throw new BusinessException(409, "该预警已被处理");
        }
        w.setStatus("已处理");
        w.setHandledBy(operator);
        w.setHandledAt(java.time.LocalDateTime.now());
        w.setHandleNote(note == null ? null : (note.length() > 250 ? note.substring(0, 250) : note));
        warningRepository.save(w);
    }
}
