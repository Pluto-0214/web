package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.domain.GraduationAppeal;
import com.yunorange.edu.domain.GraduationAudit;
import com.yunorange.edu.domain.Student;
import com.yunorange.edu.domain.TrainingPlan;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.GraduationAuditRepository;
import com.yunorange.edu.repository.StudentRepository;
import com.yunorange.edu.repository.TrainingPlanRepository;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;

/**
 * 毕业资格审核服务（对应功能明细 GRD-02）。
 *
 * <p>审核规则全部来自培养方案，不在代码里写死 160 学分之类的魔法数字：</p>
 * <ol>
 *   <li>已修总学分 ≥ 方案总学分；</li>
 *   <li>已修必修学分 ≥ 方案必修要求；</li>
 *   <li>已修选修学分 ≥ 方案选修要求；</li>
 *   <li>平均绩点 ≥ 方案最低绩点。</li>
 * </ol>
 *
 * <p>批量预审判定 120 个学生只需要 4 条规则 × N 次计算，结果落库成快照，
 * 这样可以回答「上一次审核时他到底是什么状态」，也方便导出。</p>
 */
@Service
public class GraduationService {

    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");

    private final GraduationAuditRepository auditRepository;
    private final TrainingPlanRepository planRepository;
    private final StudentRepository studentRepository;
    private final CreditService creditService;
    private final com.yunorange.edu.repository.GraduationAppealRepository appealRepository;
    private final NotificationService notificationService;
    private final CurrentUser currentUser;
    private final ScopeHelper scopeHelper;

    public GraduationService(GraduationAuditRepository auditRepository, TrainingPlanRepository planRepository,
                             StudentRepository studentRepository, CreditService creditService,
                             com.yunorange.edu.repository.GraduationAppealRepository appealRepository,
                             NotificationService notificationService, CurrentUser currentUser,
                             ScopeHelper scopeHelper) {
        this.auditRepository = auditRepository;
        this.planRepository = planRepository;
        this.studentRepository = studentRepository;
        this.creditService = creditService;
        this.appealRepository = appealRepository;
        this.notificationService = notificationService;
        this.currentUser = currentUser;
        this.scopeHelper = scopeHelper;
    }

    /* ==================== 学生查看预审结果与申诉 ==================== */

    @Transactional(readOnly = true)
    public List<Dtos.GraduationRow> myRows() {
        Student s = currentStudent();
        return auditRepository.findByStudent_IdOrderByAuditTimeDesc(s.getId()).stream().map(this::toRow).toList();
    }

    @Transactional
    public Dtos.GraduationAppealRow submitAppeal(Dtos.GraduationAppealRequest req) {
        Student s = currentStudent();
        if (req == null || req.auditId() == null) {
            throw new BusinessException("请选择要申诉的预审记录");
        }
        if (!StringUtils.hasText(req.reason()) || req.reason().trim().length() < 5) {
            throw new BusinessException("申诉理由至少 5 个字");
        }
        GraduationAudit a = auditRepository.findById(req.auditId())
                .orElseThrow(() -> new BusinessException("预审记录不存在"));
        if (a.getStudent() == null || !a.getStudent().getId().equals(s.getId())) {
            throw new BusinessException(403, "只能对自己的预审结果申诉");
        }
        if ("PASS".equals(a.getResult())) {
            throw new BusinessException("预审已通过，无需申诉");
        }
        if (appealRepository.existsByAuditIdAndStudentIdAndStatusIn(a.getId(), s.getId(), List.of("待处理", "已受理"))) {
            throw new BusinessException(409, "这条预审结果已有处理中的申诉，请等待回复");
        }
        GraduationAppeal ap = new GraduationAppeal();
        ap.setAuditId(a.getId());
        ap.setStudentId(s.getId());
        ap.setReason(req.reason().trim());
        appealRepository.save(ap);
        notificationService.notifyAllAffairs("GRAD_APPEAL", s.getName() + " 对毕业预审结果提出申诉",
                "申诉理由：" + ap.getReason() + "。请在「毕业审核」页处理。", "GRADUATION", ap.getId());
        return toAppealRow(ap);
    }

    @Transactional(readOnly = true)
    public List<Dtos.GraduationAppealRow> myAppeals() {
        Student s = currentStudent();
        return appealRepository.findByStudentIdOrderByCreatedAtDesc(s.getId()).stream()
                .map(this::toAppealRow).toList();
    }

    @Transactional(readOnly = true)
    public PageResult<Dtos.GraduationAppealRow> appealPage(int page, int size, String status) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);
        org.springframework.data.domain.Pageable pageable =
                PageRequest.of(safePage - 1, safeSize, Sort.by(Sort.Direction.DESC, "createdAt"));
        Page<GraduationAppeal> data = StringUtils.hasText(status)
                ? appealRepository.findByStatusOrderByCreatedAtDesc(status, pageable)
                : appealRepository.findAllByOrderByCreatedAtDesc(pageable);
        List<Dtos.GraduationAppealRow> rows = data.getContent().stream().map(this::toAppealRow).toList();
        return PageResult.of(rows, data.getTotalElements(), safePage, safeSize);
    }

    @Transactional
    public void handleAppeal(Long id, Dtos.AppealHandleRequest req, String handler) {
        GraduationAppeal ap = appealRepository.findById(id)
                .orElseThrow(() -> new BusinessException("申诉不存在：" + id));
        if (!"待处理".equals(ap.getStatus())) {
            throw new BusinessException(409, "该申诉已处理，无需重复操作");
        }
        String st = req == null ? null : req.status();
        if (!"已受理".equals(st) && !"已驳回".equals(st)) {
            throw new BusinessException("处理结果只能是「已受理」或「已驳回」");
        }
        if (!StringUtils.hasText(req.reply())) {
            throw new BusinessException("请填写回复内容");
        }
        ap.setStatus(st);
        ap.setReply(req.reply().trim().length() > 480 ? req.reply().trim().substring(0, 480) : req.reply().trim());
        ap.setHandledBy(handler);
        ap.setHandledAt(java.time.LocalDateTime.now());
        appealRepository.save(ap);
        Student s = studentRepository.findById(ap.getStudentId()).orElse(null);
        if (s != null) {
            notificationService.notifyUser(s.getUserId(), "GRAD_APPEAL_RESULT",
                    "你的毕业预审申诉" + st, "院系教务回复：" + ap.getReply(), "GRADUATION", ap.getId());
        }
    }

    private Student currentStudent() {
        return studentRepository.findByUserId(currentUser.id())
                .orElseThrow(() -> new BusinessException("当前账号没有关联学籍档案"));
    }

    private Dtos.GraduationAppealRow toAppealRow(GraduationAppeal ap) {
        Student s = studentRepository.findById(ap.getStudentId()).orElse(null);
        return new Dtos.GraduationAppealRow(ap.getId(), ap.getAuditId(), ap.getStudentId(),
                s == null ? null : s.getStudentNo(), s == null ? null : s.getName(),
                ap.getReason(), ap.getStatus(), ap.getReply(),
                ap.getCreatedAt() == null ? null : TIME_FMT.format(ap.getCreatedAt()),
                ap.getHandledBy(),
                ap.getHandledAt() == null ? null : TIME_FMT.format(ap.getHandledAt()));
    }

    /** 按「专业 + 年级」批量预审 */
    @Transactional
    public Dtos.BatchResult batchAudit(Long majorId, Integer grade) {
        if (majorId == null || grade == null) {
            throw new BusinessException("请选择专业与年级");
        }
        TrainingPlan plan = planRepository.findByMajor_IdAndGrade(majorId, grade)
                .orElseThrow(() -> new BusinessException("该专业年级还没有配置培养方案"));
        Long scopedDept = scopeHelper.deptId();
        if (scopedDept != null && (plan.getMajor() == null || plan.getMajor().getDept() == null
                || !scopedDept.equals(plan.getMajor().getDept().getId()))) {
            throw new BusinessException(403, "只能预审本院专业的培养方案");
        }

        List<Student> students = studentRepository.findByClassInfo_Major_IdAndEnrollYear(majorId, grade);
        if (students.isEmpty()) {
            throw new BusinessException("该专业年级下没有学生");
        }

        // 批量预审只生成/刷新「系统预审」快照：
        // ① 已人工审核的学生保持不变（不会被批量预审覆盖）；
        // ② 就地更新原记录而不是删除重建，避免申诉引用的旧预审记录被删导致外键冲突。
        int pass = 0, fail = 0, skipped = 0;
        for (Student s : students) {
            List<GraduationAudit> hist = auditRepository.findByStudent_IdOrderByAuditTimeDesc(s.getId());
            GraduationAudit existing = hist.isEmpty() ? null : hist.get(0);
            if (existing != null && "MANUAL".equals(existing.getAuditMode())) {
                skipped++;
                if ("PASS".equals(existing.getResult())) {
                    pass++;
                } else {
                    fail++;
                }
                continue;
            }
            Dtos.CreditSummary cs = creditService.summary(s.getId());
            List<String> reasons = ruleReasons(cs, plan);

            GraduationAudit a = existing == null ? new GraduationAudit() : existing;
            if (existing == null) {
                a.setStudent(s);
            }
            a.setPlan(plan);
            a.setResult(reasons.isEmpty() ? "PASS" : "FAIL");
            a.setFailReason(reasons.isEmpty() ? null : truncate(String.join("；", reasons), 250));
            a.setTotalCredit(BigDecimal.valueOf(cs.earnedCredit()).setScale(1, RoundingMode.HALF_UP));
            a.setGpa(BigDecimal.valueOf(cs.gpa()).setScale(2, RoundingMode.HALF_UP));
            a.setAuditMode("AUTO");
            a.setAuditor(null);
            a.setAuditNote(null);
            a.setAuditTime(java.time.LocalDateTime.now());
            auditRepository.save(a);

            if (reasons.isEmpty()) {
                pass++;
            } else {
                fail++;
            }
        }
        return new Dtos.BatchResult(plan.getPlanName(), students.size(), pass, fail, skipped);
    }

    /* ==================== 手动审核单个学生 ==================== */

    /** 与批量预审完全相同的四条规则，供批量预审与手动审核共用 */
    private List<String> ruleReasons(Dtos.CreditSummary cs, TrainingPlan plan) {
        List<String> reasons = new ArrayList<>();
        if (cs.earnedCredit() < cs.requiredCredit()) {
            reasons.add("总学分不足（" + cs.earnedCredit() + "/" + cs.requiredCredit() + "）");
        }
        if (cs.earnedRequired() < cs.requiredRequired()) {
            reasons.add("必修学分不足（" + cs.earnedRequired() + "/" + cs.requiredRequired() + "）");
        }
        double needElective = plan.getElectiveCredit().doubleValue();
        double gotElective = Math.max(0, cs.earnedCredit() - cs.earnedRequired());
        if (gotElective < needElective) {
            reasons.add("选修学分不足（" + CreditService.round2(gotElective) + "/" + needElective + "）");
        }
        if (cs.gpa() < plan.getMinGpa().doubleValue()) {
            reasons.add("平均绩点不足（" + cs.gpa() + "/" + plan.getMinGpa() + "）");
        }
        return reasons;
    }

    /** 按学号取学生并校验院系数据范围 */
    private Student requireStudent(String studentNo) {
        if (!StringUtils.hasText(studentNo)) {
            throw new BusinessException("请输入学号");
        }
        Student s = studentRepository.findByStudentNo(studentNo.trim())
                .orElseThrow(() -> new BusinessException(404, "学生不存在：" + studentNo));
        Long scoped = scopeHelper.deptId();
        if (scoped != null && (s.getClassInfo() == null || s.getClassInfo().getMajor() == null
                || s.getClassInfo().getMajor().getDept() == null
                || !scoped.equals(s.getClassInfo().getMajor().getDept().getId()))) {
            throw new BusinessException(403, "只能审核本院学生");
        }
        return s;
    }

    /** 该学生专业年级的培养方案 */
    private TrainingPlan requirePlan(Student s) {
        Long majorId = s.getClassInfo() == null || s.getClassInfo().getMajor() == null
                ? null : s.getClassInfo().getMajor().getId();
        return planRepository.findByMajor_IdAndGrade(majorId, s.getEnrollYear())
                .orElseThrow(() -> new BusinessException(409,
                        "该学生所在专业年级（" + s.getEnrollYear() + " 级）还没有配置培养方案，无法审核"));
    }

    /** 手动审核：查询某学生的学分/绩点并给出系统判定，供教务确认 */
    @Transactional(readOnly = true)
    public Dtos.GraduationCheckPreview preview(String studentNo) {
        Student s = requireStudent(studentNo);
        TrainingPlan plan = requirePlan(s);
        Dtos.CreditSummary cs = creditService.summary(s.getId());
        List<String> reasons = ruleReasons(cs, plan);
        String auto = reasons.isEmpty() ? "PASS" : "FAIL";
        String autoReason = reasons.isEmpty() ? null : truncate(String.join("；", reasons), 250);
        List<GraduationAudit> hist = auditRepository.findByStudent_IdOrderByAuditTimeDesc(s.getId());
        GraduationAudit latest = hist.isEmpty() ? null : hist.get(0);
        double needElective = plan.getElectiveCredit().doubleValue();
        double gotElective = Math.max(0, cs.earnedCredit() - cs.earnedRequired());
        return new Dtos.GraduationCheckPreview(s.getId(), s.getStudentNo(), s.getName(),
                s.getClassInfo() == null || s.getClassInfo().getMajor() == null ? null
                        : s.getClassInfo().getMajor().getMajorName(),
                s.getEnrollYear(), plan.getPlanName(),
                cs.requiredCredit(), cs.earnedCredit(),
                cs.earnedRequired(), cs.requiredRequired(),
                needElective, CreditService.round2(gotElective),
                cs.gpa(), plan.getMinGpa().doubleValue(),
                auto, autoReason,
                latest == null ? null : latest.getResult(),
                latest == null || latest.getAuditTime() == null ? null : TIME_FMT.format(latest.getAuditTime()),
                s.getArchived() == null ? 0 : s.getArchived());
    }

    /** 手动审核：写入一条 MANUAL 结论覆盖该学生旧快照，并通知学生 */
    @Transactional
    public Dtos.GraduationRow manualAudit(Dtos.GraduationManualRequest req) {
        if (req == null) {
            throw new BusinessException("请填写审核信息");
        }
        Student s = requireStudent(req.studentNo());
        TrainingPlan plan = requirePlan(s);
        String result = req.result() == null ? "" : req.result().toUpperCase();
        if (!"PASS".equals(result) && !"FAIL".equals(result)) {
            throw new BusinessException("审核结论只能是「通过」或「未通过」");
        }
        Dtos.CreditSummary cs = creditService.summary(s.getId());
        List<String> reasons = ruleReasons(cs, plan);
        String auto = reasons.isEmpty() ? "PASS" : "FAIL";
        String autoReason = reasons.isEmpty() ? null : truncate(String.join("；", reasons), 250);
        String note = req.reason() == null ? "" : req.reason().trim();
        if (!result.equals(auto) && !StringUtils.hasText(note)) {
            throw new BusinessException(409, "审核结论与系统判定（" + ("PASS".equals(auto) ? "通过" : "未通过")
                    + "）不一致，请填写人工审核说明");
        }
        if (note.length() > 240) {
            note = note.substring(0, 240);
        }
        // 保留原记录 id（学生的申诉可能引用旧的预审记录），就地更新为该学生的最新结论；
        // 没有旧记录时才新建，避免删除旧快照触发申诉外键冲突。
        List<GraduationAudit> hist = auditRepository.findByStudent_IdOrderByAuditTimeDesc(s.getId());
        GraduationAudit a = hist.isEmpty() ? new GraduationAudit() : hist.get(0);
        if (hist.isEmpty()) {
            a.setStudent(s);
        }
        a.setPlan(plan);
        a.setResult(result);
        a.setAuditTime(java.time.LocalDateTime.now());
        // 通过时清空未通过原因；不通过时保留规则原因（规则全达标则用说明）
        a.setFailReason("PASS".equals(result) ? null
                : (StringUtils.hasText(autoReason) ? autoReason : (StringUtils.hasText(note) ? note : "人工审核未通过")));
        a.setTotalCredit(BigDecimal.valueOf(cs.earnedCredit()).setScale(1, RoundingMode.HALF_UP));
        a.setGpa(BigDecimal.valueOf(cs.gpa()).setScale(2, RoundingMode.HALF_UP));
        a.setAuditMode("MANUAL");
        a.setAuditor(currentUser.get().getRealName());
        a.setAuditNote(StringUtils.hasText(note) ? note : null);
        auditRepository.save(a);

        // 通知学生本人（点通知可进入「我的毕业预审」）
        if (s.getUserId() != null) {
            StringBuilder content = new StringBuilder();
            content.append("审核人：").append(currentUser.get().getRealName()).append("。");
            if (StringUtils.hasText(note)) {
                content.append("说明：").append(note).append("。");
            }
            if ("FAIL".equals(result) && StringUtils.hasText(autoReason)) {
                content.append("未达标项：").append(autoReason);
            }
            if ("PASS".equals(result)) {
                content.append("已达毕业要求。");
            }
            notificationService.notifyUser(s.getUserId(), "GRADUATION",
                    "毕业审核结果：" + ("PASS".equals(result) ? "通过" : "未通过"),
                    content.toString(), "GRADUATION", a.getId());
        }
        return toRow(a);
    }

    @Transactional(readOnly = true)
    public PageResult<Dtos.GraduationRow> page(int page, int size, String status, String keyword) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        Page<GraduationAudit> data = auditRepository.findAll(buildSpec(status, keyword),
                PageRequest.of(safePage - 1, safeSize, Sort.by(Sort.Direction.DESC, "auditTime")));

        List<Dtos.GraduationRow> rows = data.getContent().stream().map(this::toRow).toList();

        return PageResult.of(rows, data.getTotalElements(), safePage, safeSize);
    }

    /** 导出用：当前筛选条件下的全部预审结果，不分页 */
    @Transactional(readOnly = true)
    public List<Dtos.GraduationRow> listAll(String status, String keyword) {
        return auditRepository.findAll(buildSpec(status, keyword),
                        Sort.by(Sort.Direction.DESC, "auditTime"))
                .stream().map(this::toRow).toList();
    }

    private Specification<GraduationAudit> buildSpec(String status, String keyword) {
        return (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            Long scopedDept = scopeHelper.deptId();
            if (scopedDept != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), scopedDept));
            }
            // 状态口径：人工审核过才算「通过 / 未通过」，否则显示「待审核」
            if ("PENDING".equals(status)) {
                ps.add(cb.notEqual(root.get("auditMode"), "MANUAL"));
            } else if (StringUtils.hasText(status)) {
                ps.add(cb.equal(root.get("auditMode"), "MANUAL"));
                ps.add(cb.equal(root.get("result"), status));
            }
            if (StringUtils.hasText(keyword)) {
                String like = "%" + keyword.trim() + "%";
                ps.add(cb.or(
                        cb.like(root.get("student").get("name"), like),
                        cb.like(root.get("student").get("studentNo"), like)));
            }
            return cb.and(ps.toArray(new Predicate[0]));
        };
    }

    private Dtos.GraduationRow toRow(GraduationAudit a) {
        return new Dtos.GraduationRow(
                a.getId(), a.getStudent().getId(), a.getStudent().getStudentNo(), a.getStudent().getName(),
                a.getPlan().getMajor().getMajorName(), a.getPlan().getGrade(), a.getResult(), a.getFailReason(),
                a.getTotalCredit() == null ? null : a.getTotalCredit().doubleValue(),
                a.getGpa() == null ? null : a.getGpa().doubleValue(),
                a.getAuditTime() == null ? null : TIME_FMT.format(a.getAuditTime()),
                a.getAuditMode(), a.getAuditor(), a.getAuditNote());
    }

    private static String truncate(String s, int max) {
        return s.length() <= max ? s : s.substring(0, max);
    }
}
