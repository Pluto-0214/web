package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/** 毕业审核结果：每次批量预审生成一批快照，便于复现与导出。 */
@Entity
@Table(name = "graduation_audit")
@Getter
@Setter
@NoArgsConstructor
public class GraduationAudit {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "student_id")
    private Student student;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "plan_id")
    private TrainingPlan plan;

    /** PASS / FAIL */
    @Column(nullable = false, length = 10)
    private String result;

    /** 未通过时的原因明细，多项用「；」连接 */
    @Column(name = "fail_reason", length = 255)
    private String failReason;

    @Column(name = "total_credit", precision = 5, scale = 1)
    private BigDecimal totalCredit;

    @Column(precision = 3, scale = 2)
    private BigDecimal gpa;

    @Column(name = "audit_time", nullable = false)
    private LocalDateTime auditTime = LocalDateTime.now();

    /** AUTO=批量自动预审，MANUAL=人工手动审核 */
    @Column(name = "audit_mode", nullable = false, length = 10)
    private String auditMode = "AUTO";

    /** 人工审核人（真实姓名） */
    @Column(length = 50)
    private String auditor;

    /** 人工审核说明 */
    @Column(name = "audit_note", length = 255)
    private String auditNote;
}
