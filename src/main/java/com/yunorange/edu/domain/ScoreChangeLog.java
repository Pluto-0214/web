package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/**
 * 成绩修改留痕（对应功能：成绩留痕）。
 *
 * <p>任课老师改分、加行、删行都会写一条，记录「旧值 → 新值、操作人、时间」。
 * 学号与课程名直接冗余存一份，避免以后学生或成绩被改动后查不到历史。</p>
 */
@Entity
@Table(name = "score_change_log")
@Getter
@Setter
@NoArgsConstructor
public class ScoreChangeLog {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "score_id", nullable = false)
    private Long scoreId;

    @Column(name = "student_no", nullable = false, length = 20)
    private String studentNo;

    @Column(name = "course_name", nullable = false, length = 100)
    private String courseName;

    @Column(length = 20)
    private String semester;

    @Column(name = "old_score")
    private Double oldScore;

    @Column(name = "new_score")
    private Double newScore;

    /** UPDATE / CREATE / DELETE */
    @Column(nullable = false, length = 20)
    private String action;

    @Column(nullable = false, length = 50)
    private String operator;

    @Column(name = "operator_id")
    private Long operatorId;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
