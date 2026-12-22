package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/**
 * 学籍异动申请表 —— 本系统核心状态机所在（三级审批）。
 *
 * <pre>
 *   DRAFT ──学生提交──▶ PENDING_TEACHER ──辅导员通过──▶ PENDING_AFFAIRS ──院系教务通过──▶ APPROVED ──归档──▶ ARCHIVED
 *                              │                              │
 *                              └──辅导员驳回──▶ REJECTED        └──院系教务驳回──▶ REJECTED
 * </pre>
 *
 * <p>version 字段用于乐观锁：两个审核人同时打开同一条待办，A 先提交后 version 变为 1，
 * B 再提交时带着旧的 version=0，Service 比对不上就抛 409「该申请已被处理」。</p>
 */
@Entity
@Table(name = "student_status_change")
@Getter
@Setter
@NoArgsConstructor
public class StudentStatusChange {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "student_id")
    private Student student;

    /** 休学 / 复学 / 转专业 / 退学 */
    @Column(name = "change_type", nullable = false, length = 20)
    private String changeType;

    @Column(nullable = false, length = 255)
    private String reason;

    /** DRAFT / PENDING_TEACHER / PENDING_AFFAIRS / APPROVED / REJECTED / ARCHIVED */
    @Column(nullable = false, length = 20)
    private String status = "DRAFT";

    @Column(name = "apply_time", nullable = false)
    private LocalDateTime applyTime = LocalDateTime.now();

    /** 第一关：辅导员审核 */
    @Column(name = "teacher_auditor", length = 50)
    private String teacherAuditor;

    @Column(name = "teacher_opinion", length = 255)
    private String teacherOpinion;

    @Column(name = "teacher_audit_time")
    private LocalDateTime teacherAuditTime;

    /** 第二关：院系教务终审 */
    @Column(name = "audit_by", length = 50)
    private String auditBy;

    @Column(name = "audit_opinion", length = 255)
    private String auditOpinion;

    @Column(name = "audit_time")
    private LocalDateTime auditTime;

    @Column(name = "archive_time")
    private LocalDateTime archiveTime;

    @Column(nullable = false)
    private Integer version = 0;
}
