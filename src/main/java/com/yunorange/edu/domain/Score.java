package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/**
 * 成绩表。
 * <p>绩点换算规则写在这里的设计里：score ≥ 60 时 绩点 =（总评 − 50）/ 10，否则记 0；
 * GPA = Σ(绩点 × 学分) / Σ学分。这个口径在代码里只出现一次（ScoreService），
 * 避免前后端各算一遍导致对不上。</p>
 */
@Entity
@Table(name = "score")
@Getter
@Setter
@NoArgsConstructor
public class Score {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "student_id")
    private Student student;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "course_id")
    private Course course;

    /** 学期，如 2024-2025-1 */
    @Column(nullable = false, length = 20)
    private String semester;

    @Column(name = "total_score", nullable = false)
    private double totalScore;

    @Column(name = "grade_point", nullable = false)
    private double gradePoint;

    /** 1 及格，0 不及格（数据库用 tinyint 存布尔） */
    @Column(name = "is_pass", nullable = false)
    private Integer isPass;

    /** 正考 / 补考 / 重修 */
    @Column(name = "exam_type", nullable = false, length = 10)
    private String examType = "正考";

    /** 1=已发布（学生与学分/预警/毕业计算可见），0=未发布 */
    @Column(nullable = false)
    private Integer published = 0;

    @Column(name = "published_at")
    private LocalDateTime publishedAt;
}
