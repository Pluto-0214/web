package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/**
 * 学业预警记录。
 * <p>生成规则（WarningService）：同一学期挂科 ≥ 2 门 → 成绩预警；
 * 已修学分落后同年级方案进度 ≥ 10 学分 → 学分预警。</p>
 */
@Entity
@Table(name = "warning_record")
@Getter
@Setter
@NoArgsConstructor
public class WarningRecord {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "student_id")
    private Student student;

    @Column(nullable = false, length = 20)
    private String semester;

    /** 成绩预警 / 学分预警 */
    @Column(name = "warning_type", nullable = false, length = 20)
    private String warningType;

    @Column(nullable = false, length = 255)
    private String detail;

    /** 未处理 / 已处理 */
    @Column(nullable = false, length = 10)
    private String status = "未处理";

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
