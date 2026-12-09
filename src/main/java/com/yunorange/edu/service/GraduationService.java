package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.common.PageResult;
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

    public GraduationService(GraduationAuditRepository auditRepository, TrainingPlanRepository planRepository,
                             StudentRepository studentRepository, CreditService creditService) {
        this.auditRepository = auditRepository;
        this.planRepository = planRepository;
        this.studentRepository = studentRepository;
        this.creditService = creditService;
    }

    /** 按「专业 + 年级」批量预审 */
    @Transactional
    public Dtos.BatchResult batchAudit(Long majorId, Integer grade) {
        if (majorId == null || grade == null) {
            throw new BusinessException("请选择专业与年级");
        }
        TrainingPlan plan = planRepository.findByMajor_IdAndGrade(majorId, grade)
                .orElseThrow(() -> new BusinessException("该专业年级还没有配置培养方案"));

        List<Student> students = studentRepository.findByClassInfo_Major_IdAndEnrollYear(majorId, grade);
        if (students.isEmpty()) {
            throw new BusinessException("该专业年级下没有学生");
        }

        // 先清掉旧快照，避免重复预审导致结果重复堆积
        auditRepository.deleteByStudentIds(students.stream().map(Student::getId).toList());

        int pass = 0, fail = 0;
        for (Student s : students) {
            Dtos.CreditSummary cs = creditService.summary(s.getId());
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

            GraduationAudit a = new GraduationAudit();
            a.setStudent(s);
            a.setPlan(plan);
            a.setResult(reasons.isEmpty() ? "PASS" : "FAIL");
            a.setFailReason(reasons.isEmpty() ? null : truncate(String.join("；", reasons), 250));
            a.setTotalCredit(BigDecimal.valueOf(cs.earnedCredit()).setScale(1, RoundingMode.HALF_UP));
            a.setGpa(BigDecimal.valueOf(cs.gpa()).setScale(2, RoundingMode.HALF_UP));
            auditRepository.save(a);

            if (reasons.isEmpty()) {
                pass++;
            } else {
                fail++;
            }
        }
        return new Dtos.BatchResult(plan.getPlanName(), students.size(), pass, fail);
    }

    @Transactional(readOnly = true)
    public PageResult<Dtos.GraduationRow> page(int page, int size, String result, String keyword) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        Page<GraduationAudit> data = auditRepository.findAll(buildSpec(result, keyword),
                PageRequest.of(safePage - 1, safeSize, Sort.by(Sort.Direction.DESC, "auditTime")));

        List<Dtos.GraduationRow> rows = data.getContent().stream().map(this::toRow).toList();

        return PageResult.of(rows, data.getTotalElements(), safePage, safeSize);
    }

    /** 导出用：当前筛选条件下的全部预审结果，不分页 */
    @Transactional(readOnly = true)
    public List<Dtos.GraduationRow> listAll(String result, String keyword) {
        return auditRepository.findAll(buildSpec(result, keyword),
                        Sort.by(Sort.Direction.DESC, "auditTime"))
                .stream().map(this::toRow).toList();
    }

    private Specification<GraduationAudit> buildSpec(String result, String keyword) {
        return (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            if (StringUtils.hasText(result)) {
                ps.add(cb.equal(root.get("result"), result));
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
                a.getAuditTime() == null ? null : TIME_FMT.format(a.getAuditTime()));
    }

    private static String truncate(String s, int max) {
        return s.length() <= max ? s : s.substring(0, max);
    }
}
