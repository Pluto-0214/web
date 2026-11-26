package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;

/**
 * 培养方案：某专业某年级的毕业学分要求，是毕业审核的判定依据。
 * <p>毕业审核规则（写死在 GraduationService，论文里对应 3.4 节的业务规则）：
 * 已修学分 ≥ 总学分 且 必修学分达标 且 选修学分达标 且 GPA ≥ minGpa。</p>
 */
@Entity
@Table(name = "training_plan")
@Getter
@Setter
@NoArgsConstructor
public class TrainingPlan {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "plan_name", nullable = false, length = 80)
    private String planName;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "major_id")
    private Major major;

    @Column(nullable = false)
    private Integer grade;

    @Column(name = "total_credit", nullable = false, precision = 5, scale = 1)
    private BigDecimal totalCredit;

    @Column(name = "required_credit", nullable = false, precision = 5, scale = 1)
    private BigDecimal requiredCredit;

    @Column(name = "elective_credit", nullable = false, precision = 5, scale = 1)
    private BigDecimal electiveCredit;

    @Column(name = "min_gpa", nullable = false, precision = 3, scale = 2)
    private BigDecimal minGpa;
}
