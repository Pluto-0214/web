package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.domain.ApprovalStage;
import com.yunorange.edu.domain.Student;
import com.yunorange.edu.domain.StudentStatusChange;
import com.yunorange.edu.domain.SysUser;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.StudentRepository;
import com.yunorange.edu.repository.StudentStatusChangeRepository;
import com.yunorange.edu.repository.SysUserRepository;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * 学籍异动审批服务 —— 三级审批链（对应功能 CHG-01~05）。
 *
 * <pre>
 *   学生提交       辅导员审核        院系教务终审
 *   DRAFT ──▶ PENDING_TEACHER ──▶ PENDING_AFFAIRS ──▶ APPROVED ──▶ ARCHIVED
 *                    │                     │
 *                    └─驳回─▶ REJECTED     └─驳回─▶ REJECTED
 * </pre>
 *
 * <p>业务规则：</p>
 * <ol>
 *   <li>同一学生同时只能有一条在途单（DRAFT / PENDING_TEACHER / PENDING_AFFAIRS）；</li>
 *   <li>驳回必须写意见，学生才能知道要补什么材料；</li>
 *   <li>审批带 version 乐观锁，两个审核人同时处理时后提交者收到 409；</li>
 *   <li>院系教务通过后才回写学籍状态；每一步都会给相关人推送站内通知。</li>
 * </ol>
 */
@Service
public class StatusChangeService {

    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");
    private static final Set<String> TYPES = Set.of("休学", "复学", "转专业", "退学");
    private static final List<String> IN_FLIGHT = List.of("DRAFT", "PENDING_TEACHER", "PENDING_AFFAIRS");

    /** 院系教务通过后回写学籍状态的映射表 */
    private static final Map<String, String> STATUS_AFTER_APPROVE = Map.of(
            "休学", "休学",
            "复学", "在读",
            "转专业", "转专业",
            "退学", "退学"
    );

    private final StudentStatusChangeRepository changeRepository;
    private final StudentRepository studentRepository;
    private final SysUserRepository userRepository;
    private final TeacherService teacherService;
    private final NotificationService notificationService;
    private final CurrentUser currentUser;
    private final com.yunorange.edu.repository.ApprovalStageRepository approvalStageRepository;
    private final ScopeHelper scopeHelper;

    public StatusChangeService(StudentStatusChangeRepository changeRepository,
                               StudentRepository studentRepository,
                               SysUserRepository userRepository,
                               TeacherService teacherService,
                               NotificationService notificationService,
                               CurrentUser currentUser,
                               com.yunorange.edu.repository.ApprovalStageRepository approvalStageRepository,
                               ScopeHelper scopeHelper) {
        this.changeRepository = changeRepository;
        this.studentRepository = studentRepository;
        this.userRepository = userRepository;
        this.teacherService = teacherService;
        this.notificationService = notificationService;
        this.currentUser = currentUser;
        this.approvalStageRepository = approvalStageRepository;
        this.scopeHelper = scopeHelper;
    }

    /* ==================== 查询 ==================== */

    @Transactional(readOnly = true)
    public PageResult<Dtos.StatusChangeRow> page(int page, int size, String status,
                                                 String changeType, String keyword) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        String role = currentUser.role();
        List<Long> scopeClassIds = null;
        Long scopeStudentId = null;
        if ("COUNSELOR".equals(role)) {
            scopeClassIds = teacherService.classIdsOfTeacher(currentUser.teacherId());
            if (scopeClassIds.isEmpty()) {
                return PageResult.of(List.of(), 0, safePage, safeSize);
            }
        } else if ("STUDENT".equals(role)) {
            scopeStudentId = studentRepository.findByUserId(currentUser.id())
                    .map(Student::getId).orElse(-1L);
        }

        final List<Long> classes = scopeClassIds;
        final Long studentId = scopeStudentId;
        final Long deptScope = scopeHelper.deptId();

        Specification<StudentStatusChange> spec = (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (StringUtils.hasText(status)) {
                ps.add(cb.equal(root.get("status"), status));
            }
            if (StringUtils.hasText(changeType)) {
                ps.add(cb.equal(root.get("changeType"), changeType));
            }
            if (StringUtils.hasText(keyword)) {
                String like = "%" + keyword.trim() + "%";
                ps.add(cb.or(
                        cb.like(root.get("student").get("name"), like),
                        cb.like(root.get("student").get("studentNo"), like)));
            }
            if (classes != null) {
                ps.add(root.get("student").get("classInfo").get("id").in(classes));
            }
            if (studentId != null) {
                ps.add(cb.equal(root.get("student").get("id"), studentId));
            }
            if (deptScope != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), deptScope));
            }
            return cb.and(ps.toArray(new Predicate[0]));
        };

        Page<StudentStatusChange> data = changeRepository.findAll(spec,
                PageRequest.of(safePage - 1, safeSize, Sort.by(Sort.Direction.DESC, "applyTime")));
        List<Dtos.StatusChangeRow> rows = data.getContent().stream().map(this::toRow).toList();
        return PageResult.of(rows, data.getTotalElements(), safePage, safeSize);
    }

    /** 单条详情：审核弹窗用它取到最新 version，避免拿到列表里的旧数据 */
    @Transactional(readOnly = true)
    public Dtos.StatusChangeRow detail(Long id) {
        return toRow(get(id));
    }

    /* ==================== 学生侧：申请与提交 ==================== */

    @Transactional
    public Dtos.StatusChangeRow apply(Dtos.StatusChangeApply req) {
        if (!TYPES.contains(req.changeType())) {
            throw new BusinessException("异动类型不合法，只能是：" + String.join("/", TYPES));
        }
        if (!StringUtils.hasText(req.reason()) || req.reason().trim().length() < 6) {
            throw new BusinessException("申请原因至少 6 个字，便于老师审核");
        }

        // 学生只能给自己提申请：后端强制用自己的学籍 id，不信任前端传值
        Long studentId = req.studentId();
        if ("STUDENT".equals(currentUser.role())) {
            studentId = studentRepository.findByUserId(currentUser.id())
                    .map(Student::getId)
                    .orElseThrow(() -> new BusinessException("当前账号没有关联学籍档案"));
        }
        if (studentId == null) {
            throw new BusinessException("请指定学生");
        }

        final Long targetId = studentId;
        Student student = studentRepository.findById(targetId)
                .orElseThrow(() -> new BusinessException("学生不存在：" + targetId));

        if (changeRepository.existsByStudent_IdAndStatusIn(student.getId(), IN_FLIGHT)) {
            throw new BusinessException(409, "该学生已有未办结的异动申请，请先完成或等待审核");
        }

        StudentStatusChange c = new StudentStatusChange();
        c.setStudent(student);
        c.setChangeType(req.changeType());
        c.setReason(req.reason().trim());
        c.setStatus("DRAFT");
        c.setApplyTime(LocalDateTime.now());
        c.setVersion(0);
        changeRepository.save(c);
        return toRow(c);
    }

    /** 学生提交：DRAFT → PENDING_TEACHER，只提醒当前环节的审核人，并同步告知学生 */
    @Transactional
    public Dtos.StatusChangeRow submit(Long id) {
        StudentStatusChange c = get(id);
        if (!"DRAFT".equals(c.getStatus())) {
            throw new BusinessException(409, "只有草稿状态的申请才能提交，当前状态：" + statusText(c.getStatus()));
        }
        // 审批流配置：辅导员环节关闭时直接进入待院系教务终审
        boolean teacherStage = stageEnabled("TEACHER");
        c.setStatus(teacherStage ? "PENDING_TEACHER" : "PENDING_AFFAIRS");
        c.setApplyTime(LocalDateTime.now());
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);

        Student s = c.getStudent();
        Long studentUserId = studentUserId(s);
        Long deptId = s.getClassInfo().getMajor().getDept().getId();
        if (teacherStage) {
            // 当前环节是辅导员：只通知本班辅导员，院系教务此时不提醒
            Long counselorUserId = teacherService.counselorUserIdOfClass(s.getClassInfo().getId());
            notificationService.changeSubmitted(s.getName(), c.getChangeType(), c.getId(), counselorUserId,
                    "申请原因：" + c.getReason() + "。请辅导员先在「异动审批」中审核，再提交院系教务终审。");
            notificationService.changeProgress(studentUserId, NotificationService.CHANGE_SUBMITTED,
                    "你的" + c.getChangeType() + "申请已提交，等待辅导员审核",
                    "当前状态：待辅导员审核。辅导员审核通过或驳回后会再次通知你。", c.getId());
        } else {
            // 审批流配置关闭了辅导员环节：直接进入院系教务，只通知教务 + 学生
            notificationService.notifyAllAffairs("CHANGE_SUBMITTED", s.getName() + " 提交了" + c.getChangeType() + "申请",
                    "申请原因：" + c.getReason() + "。请在「异动审批」中终审。", "CHANGE", c.getId(), deptId);
            notificationService.changeProgress(studentUserId, NotificationService.CHANGE_SUBMITTED,
                    "你的" + c.getChangeType() + "申请已提交，等待院系教务终审",
                    "当前状态：待院系教务终审（辅导员审核环节已关闭）。", c.getId());
        }
        return toRow(c);
    }

    /**
     * 学生修改草稿：只允许改自己的、且处于草稿状态的申请（异动类型 / 申请原因）。
     * 审核中的申请需要先撤回为草稿再修改。
     */
    @Transactional
    public Dtos.StatusChangeRow update(Long id, Dtos.StatusChangeApply req) {
        StudentStatusChange c = get(id);
        checkOwn(c);
        if (!"DRAFT".equals(c.getStatus())) {
            throw new BusinessException(409, "只有草稿状态的申请可以修改；审核中的申请请先撤回，当前状态："
                    + statusText(c.getStatus()));
        }
        if (req == null || !TYPES.contains(req.changeType())) {
            throw new BusinessException("不支持的异动类型：" + (req == null ? null : req.changeType()));
        }
        if (!StringUtils.hasText(req.reason()) || req.reason().trim().length() < 6) {
            throw new BusinessException("申请原因至少 6 个字，便于老师审核");
        }
        c.setChangeType(req.changeType());
        c.setReason(req.reason().trim());
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);
        return toRow(c);
    }

    /** 学生撤回：审核中（待辅导员审核 / 待院系教务终审）→ 回到草稿；管理员/教务也可处理 */
    @Transactional
    public Dtos.StatusChangeRow withdraw(Long id) {
        StudentStatusChange c = get(id);
        checkOwn(c);
        if (!"PENDING_TEACHER".equals(c.getStatus()) && !"PENDING_AFFAIRS".equals(c.getStatus())) {
            throw new BusinessException(409, "只有审核中的申请（待辅导员审核 / 待院系教务终审）可以撤回，当前状态："
                    + statusText(c.getStatus()));
        }
        c.setStatus("DRAFT");
        // 撤回后重新提交要从头走审批：清空已产生的中间审核结论
        c.setTeacherAuditor(null);
        c.setTeacherOpinion(null);
        c.setTeacherAuditTime(null);
        c.setAuditBy(null);
        c.setAuditOpinion(null);
        c.setAuditTime(null);
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);
        return toRow(c);
    }

    /** 删除草稿：只有草稿状态、且是本人（或管理员/教务）才能删 */
    @Transactional
    public void deleteDraft(Long id) {
        StudentStatusChange c = get(id);
        checkOwn(c);
        if (!"DRAFT".equals(c.getStatus())) {
            throw new BusinessException(409, "只有草稿可以删除，已提交的申请请走撤回流程");
        }
        changeRepository.delete(c);
    }

    private void checkOwn(StudentStatusChange c) {
        if ("ADMIN".equals(currentUser.role()) || "AFFAIRS".equals(currentUser.role())) {
            return;
        }
        Long own = studentRepository.findByUserId(currentUser.id())
                .map(Student::getId).orElse(null);
        if (own == null || !own.equals(c.getStudent().getId())) {
            throw new BusinessException(403, "只能操作自己的申请");
        }
    }

    /* ==================== 辅导员：第一关审核 ==================== */

    @Transactional
    public Dtos.StatusChangeRow teacherAudit(Long id, Dtos.AuditRequest req, String auditor) {
        StudentStatusChange c = get(id);
        if (!"PENDING_TEACHER".equals(c.getStatus())) {
            throw new BusinessException(409, "该申请不在「待辅导员审核」状态，当前：" + statusText(c.getStatus()));
        }
        requireStageRole("TEACHER");
        // 辅导员只能审自己班的学生
        Long classId = c.getStudent().getClassInfo().getId();
        if ("COUNSELOR".equals(currentUser.role())) {
            List<Long> myClasses = teacherService.classIdsOfTeacher(currentUser.teacherId());
            if (!myClasses.contains(classId)) {
                throw new BusinessException(403, "只能审核本班学生的申请");
            }
        }
        if (req.version() != null && !req.version().equals(c.getVersion())) {
            throw new BusinessException(409, "该申请已被处理，请刷新后重试");
        }

        String result = req.result() == null ? "" : req.result().toUpperCase();
        if (!"APPROVED".equals(result) && !"REJECTED".equals(result)) {
            throw new BusinessException("审核结论只能是 APPROVED 或 REJECTED");
        }
        if ("REJECTED".equals(result) && !StringUtils.hasText(req.opinion())) {
            throw new BusinessException("驳回时必须填写审核意见");
        }

        c.setTeacherAuditor(auditor);
        c.setTeacherOpinion(req.opinion());
        c.setTeacherAuditTime(LocalDateTime.now());
        c.setStatus("APPROVED".equals(result) ? "PENDING_AFFAIRS" : "REJECTED");
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);

        Student s = c.getStudent();
        Long studentUserId = studentUserId(s);
        Long deptId = s.getClassInfo().getMajor().getDept().getId();
        if ("APPROVED".equals(result)) {
            // 辅导员通过后才通知院系教务终审
            notificationService.changeTeacherPassed(s.getName(), c.getChangeType(), c.getId(),
                    "辅导员 " + auditor + " 已通过，请院系教务在「异动审批」中终审。", deptId);
            notificationService.changeProgress(studentUserId, NotificationService.CHANGE_TEACHER_PASSED,
                    "你的" + c.getChangeType() + "申请已通过辅导员审核，等待院系教务终审",
                    "当前状态：待院系教务终审。院系教务终审后会再次通知你。", c.getId());
        } else {
            // 辅导员驳回：只通知学生本人，不需要提醒其他审核人
            notificationService.changeProgress(studentUserId, NotificationService.CHANGE_RESULT,
                    "你的" + c.getChangeType() + "申请被辅导员驳回",
                    "驳回意见：" + req.opinion(), c.getId());
        }
        return toRow(c);
    }

    /* ==================== 院系教务：终审与归档 ==================== */

    @Transactional
    public Dtos.StatusChangeRow audit(Long id, Dtos.AuditRequest req, String auditor) {
        requireStageRole("AFFAIRS");
        StudentStatusChange c = get(id);
        if (!"PENDING_AFFAIRS".equals(c.getStatus())) {
            throw new BusinessException(409, "该申请不在「待院系教务终审」状态，当前：" + statusText(c.getStatus()));
        }
        if (req.version() != null && !req.version().equals(c.getVersion())) {
            throw new BusinessException(409, "该申请已被其他院系教务处理，请刷新后重试");
        }
        String result = req.result() == null ? "" : req.result().toUpperCase();
        if (!"APPROVED".equals(result) && !"REJECTED".equals(result)) {
            throw new BusinessException("审核结论只能是 APPROVED 或 REJECTED");
        }
        if ("REJECTED".equals(result) && !StringUtils.hasText(req.opinion())) {
            throw new BusinessException("驳回时必须填写审核意见");
        }

        c.setStatus(result);
        c.setAuditBy(auditor);
        c.setAuditOpinion(req.opinion());
        c.setAuditTime(LocalDateTime.now());
        c.setVersion(c.getVersion() + 1);

        Student s = c.getStudent();
        if ("APPROVED".equals(result)) {
            s.setStatus(STATUS_AFTER_APPROVE.getOrDefault(c.getChangeType(), s.getStatus()));
            studentRepository.save(s);
        }
        changeRepository.save(c);

        Long counselorUserId = teacherService.counselorUserIdOfClass(s.getClassInfo().getId());
        notificationService.changeResult(s.getName(), c.getChangeType(),
                "APPROVED".equals(result) ? "已通过" : "被院系教务驳回",
                c.getId(), studentUserId(s), counselorUserId,
                "APPROVED".equals(result)
                        ? "院系教务已通过，学籍状态已同步更新。"
                        : "驳回意见：" + req.opinion());
        return toRow(c);
    }

    @Transactional
    public Dtos.StatusChangeRow archive(Long id) {
        StudentStatusChange c = get(id);
        if (!"APPROVED".equals(c.getStatus())) {
            throw new BusinessException(409, "只有审核通过的申请才能归档");
        }
        c.setStatus("ARCHIVED");
        c.setArchiveTime(LocalDateTime.now());
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);
        Student s = c.getStudent();
        notificationService.changeProgress(studentUserId(s), NotificationService.CHANGE_RESULT,
                "你的" + c.getChangeType() + "申请已归档",
                "当前状态：已归档，异动流程结束。", c.getId());
        return toRow(c);
    }

    /* ==================== 内部方法 ==================== */

    private Long studentUserId(Student s) {
        if (s.getUserId() != null) {
            return s.getUserId();
        }
        return userRepository.findByUsername(s.getStudentNo()).map(SysUser::getId).orElse(null);
    }

    private ApprovalStage stage(String code) {
        return approvalStageRepository.findById(code).orElse(null);
    }

    private boolean stageEnabled(String code) {
        ApprovalStage s = stage(code);
        return s == null || (s.getEnabled() != null && s.getEnabled() == 1);
    }

    private void requireStageRole(String code) {
        ApprovalStage s = stage(code);
        if (s == null) {
            throw new BusinessException("审批环节未配置：" + code);
        }
        if (s.getEnabled() == null || s.getEnabled() != 1) {
            throw new BusinessException(409, s.getStageName() + "环节已停用，无需由你处理");
        }
        List<String> allowed = java.util.Arrays.stream(s.getRoleCodes().split(","))
                .map(String::trim).filter(StringUtils::hasText).toList();
        if (!allowed.contains(currentUser.role())) {
            throw new BusinessException(403, "当前角色无权处理「" + s.getStageName() + "」环节");
        }
    }

    private StudentStatusChange get(Long id) {
        return changeRepository.findById(id)
                .orElseThrow(() -> new BusinessException("申请不存在：" + id));
    }

    private static String statusText(String status) {
        return switch (status) {
            case "DRAFT" -> "草稿";
            case "PENDING_TEACHER" -> "待辅导员审核";
            case "PENDING_AFFAIRS" -> "待院系教务终审";
            case "APPROVED" -> "已通过";
            case "REJECTED" -> "已驳回";
            case "ARCHIVED" -> "已归档";
            default -> status;
        };
    }

    private Dtos.StatusChangeRow toRow(StudentStatusChange c) {
        Student s = c.getStudent();
        String className = s.getClassInfo() == null ? "" : s.getClassInfo().getClassName();
        return new Dtos.StatusChangeRow(c.getId(), s.getId(), s.getStudentNo(), s.getName(), className,
                c.getChangeType(), c.getReason(), c.getStatus(),
                c.getApplyTime() == null ? null : TIME_FMT.format(c.getApplyTime()),
                c.getTeacherAuditor(), c.getTeacherOpinion(),
                c.getTeacherAuditTime() == null ? null : TIME_FMT.format(c.getTeacherAuditTime()),
                c.getAuditBy(), c.getAuditOpinion(),
                c.getAuditTime() == null ? null : TIME_FMT.format(c.getAuditTime()),
                c.getArchiveTime() == null ? null : TIME_FMT.format(c.getArchiveTime()),
                c.getVersion());
    }
}
