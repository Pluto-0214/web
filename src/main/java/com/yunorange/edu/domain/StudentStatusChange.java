package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/**
 * 学籍异动申请表 —— 本系统核心状态机所在。
 *
 * <pre>
 *   DRAFT ──提交──▶ PENDING ──通过──▶ APPROVED ──归档──▶ ARCHIVED
 *                      │
 *                      └──驳回──▶ REJECTED（学生可重新发起，生成新单据）
 * </pre>
 *
 * <p>version 字段用于乐观锁：两个教务同时打开同一条待办，A 先提交后 version 变为 1，
 * B 再提交时带着旧的 version=0，Service 比对不上就抛 409「该申请已被处理」。
 * 这样比加锁简单，也足够应对课程项目的并发场景。</p>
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

    /** DRAFT / PENDING / APPROVED / REJECTED / ARCHIVED */
    @Column(nullable = false, length = 20)
    private String status = "DRAFT";

    @Column(name = "apply_time", nullable = false)
    private LocalDateTime applyTime = LocalDateTime.now();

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
