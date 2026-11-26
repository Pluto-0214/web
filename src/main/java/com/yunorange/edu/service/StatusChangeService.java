package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.common.PageResult;
import com.yunorange.edu.domain.Student;
import com.yunorange.edu.domain.StudentStatusChange;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.StudentRepository;
import com.yunorange.edu.repository.StudentStatusChangeRepository;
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
 * 学籍异动审批服务 —— 本项目的核心业务（对应 3.4 节「提交申请—审核—归档」）。
 *
 * <p>状态机约束集中在这里，任何非法跃迁都会被拒绝：</p>
 * <pre>
 *   DRAFT    --submit-->  PENDING
 *   PENDING  --audit-->   APPROVED / REJECTED
 *   APPROVED --archive--> ARCHIVED
 * </pre>
 *
 * <p>三个业务规则：</p>
 * <ol>
 *   <li>同一学生同时只能有一条在途单（DRAFT/PENDING），防止重复申请刷单；</li>
 *   <li>驳回必须写意见，否则学生不知道要补什么材料；</li>
 *   <li>审批带 version 乐观锁：两个教务同时打开同一待办，后提交的人会收到 409。</li>
 * </ol>
 */
@Service
public class StatusChangeService {

    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");
    private static final Set<String> TYPES = Set.of("休学", "复学", "转专业", "退学");
    private static final List<String> IN_FLIGHT = List.of("DRAFT", "PENDING");

    /** 审批通过后回写学籍状态的映射表 */
    private static final Map<String, String> STATUS_AFTER_APPROVE = Map.of(
            "休学", "休学",
            "复学", "在读",
            "转专业", "转专业",
            "退学", "退学"
    );

    private final StudentStatusChangeRepository changeRepository;
    private final StudentRepository studentRepository;

    public StatusChangeService(StudentStatusChangeRepository changeRepository,
                               StudentRepository studentRepository) {
        this.changeRepository = changeRepository;
        this.studentRepository = studentRepository;
    }

    /* ==================== 查询 ==================== */

    @Transactional(readOnly = true)
    public PageResult<Dtos.StatusChangeRow> page(int page, int size, String status,
                                                 String changeType, String keyword) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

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
        if (req.studentId() == null) {
            throw new BusinessException("请指定学生");
        }
        if (!TYPES.contains(req.changeType())) {
            throw new BusinessException("异动类型不合法，只能是：" + String.join("/", TYPES));
        }
        if (!StringUtils.hasText(req.reason()) || req.reason().trim().length() < 6) {
            throw new BusinessException("申请原因至少 6 个字，便于教务审核");
        }
        Student student = studentRepository.findById(req.studentId())
                .orElseThrow(() -> new BusinessException("学生不存在：" + req.studentId()));

        // 规则 1：不允许重复的在途申请
        if (changeRepository.existsByStudent_IdAndStatusIn(student.getId(), IN_FLIGHT)) {
            throw new BusinessException(409, "该学生已有未办结的异动申请，请先完成或等待审核");
        }

        StudentStatusChange c = new StudentStatusChange();
        c.setStudent(student);
        c.setChangeType(req.changeType());
        c.setReason(req.reason().trim());
        c.setStatus("DRAFT");            // 先存草稿，学生确认后再提交
        c.setApplyTime(LocalDateTime.now());
        c.setVersion(0);
        changeRepository.save(c);
        return toRow(c);
    }

    @Transactional
    public Dtos.StatusChangeRow submit(Long id) {
        StudentStatusChange c = get(id);
        if (!"DRAFT".equals(c.getStatus())) {
            throw new BusinessException(409, "只有草稿状态的申请才能提交，当前状态：" + statusText(c.getStatus()));
        }
        c.setStatus("PENDING");
        c.setApplyTime(LocalDateTime.now());
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);
        return toRow(c);
    }

    /* ==================== 教务侧：审核与归档 ==================== */

    @Transactional
    public Dtos.StatusChangeRow audit(Long id, Dtos.AuditRequest req, String auditor) {
        StudentStatusChange c = get(id);
        if (!"PENDING".equals(c.getStatus())) {
            throw new BusinessException(409, "该申请不在待审核状态，当前状态：" + statusText(c.getStatus()));
        }
        // 规则 3：乐观锁。前端提交时带的是页面加载时的版本号
        if (req.version() != null && !req.version().equals(c.getVersion())) {
            throw new BusinessException(409, "该申请已被其他教务处理，请刷新后重试");
        }
        String result = req.result() == null ? "" : req.result().toUpperCase();
        if (!"APPROVED".equals(result) && !"REJECTED".equals(result)) {
            throw new BusinessException("审核结论只能是 APPROVED 或 REJECTED");
        }
        // 规则 2：驳回必须填写意见
        if ("REJECTED".equals(result) && !StringUtils.hasText(req.opinion())) {
            throw new BusinessException("驳回时必须填写审核意见");
        }

        c.setStatus(result);
        c.setAuditBy(auditor);
        c.setAuditOpinion(req.opinion());
        c.setAuditTime(LocalDateTime.now());
        c.setVersion(c.getVersion() + 1);

        // 通过后回写学籍状态（休学 → 学籍状态=休学，复学 → 在读 ……）
        if ("APPROVED".equals(result)) {
            Student s = c.getStudent();
            s.setStatus(STATUS_AFTER_APPROVE.getOrDefault(c.getChangeType(), s.getStatus()));
            studentRepository.save(s);
        }
        changeRepository.save(c);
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
        return toRow(c);
    }

    /* ==================== 内部方法 ==================== */

    private StudentStatusChange get(Long id) {
        return changeRepository.findById(id)
                .orElseThrow(() -> new BusinessException("申请不存在：" + id));
    }

    private static String statusText(String status) {
        return switch (status) {
            case "DRAFT" -> "草稿";
            case "PENDING" -> "待审核";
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
                c.getAuditBy(), c.getAuditOpinion(),
                c.getAuditTime() == null ? null : TIME_FMT.format(c.getAuditTime()),
                c.getArchiveTime() == null ? null : TIME_FMT.format(c.getArchiveTime()),
                c.getVersion());
    }
}
