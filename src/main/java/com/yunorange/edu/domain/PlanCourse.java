package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/**
 * 培养方案课程表：training_plan 与 course 的多对多拆解表（对应 ER 图中的 m:n）。
 * <p>拆解成中间表的好处：可以为「方案里的课程」附加属性，比如这里的学分性质和建议学期。</p>
 */
@Entity
@Table(name = "plan_course")
@Getter
@Setter
@NoArgsConstructor
public class PlanCourse {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "plan_id")
    private TrainingPlan plan;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "course_id")
    private Course course;

    /** 在方案中的性质：必修 / 选修 */
    @Column(name = "course_type", nullable = false, length = 10)
    private String courseType;

    @Column(name = "semester_no", nullable = false)
    private Integer semesterNo;
}
