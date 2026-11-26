package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/** 课程表（课程库，与具体学期无关）。 */
@Entity
@Table(name = "course")
@Getter
@Setter
@NoArgsConstructor
public class Course {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "course_no", nullable = false, unique = true, length = 20)
    private String courseNo;

    @Column(name = "course_name", nullable = false, length = 80)
    private String courseName;

    /** 学分，如 3.5；影响 GPA 加权 */
    @Column(nullable = false)
    private double credit;

    /** 必修 / 选修 */
    @Column(name = "course_type", nullable = false, length = 10)
    private String courseType;
}
