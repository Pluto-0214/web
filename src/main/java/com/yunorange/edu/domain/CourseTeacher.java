package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/** 课程—任课教师关联：一门课对应一名任课老师，用于「按课程生成教师账号」与成绩录入的数据范围控制。 */
@Entity
@Table(name = "course_teacher")
@Getter
@Setter
@NoArgsConstructor
public class CourseTeacher {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "course_id", nullable = false)
    private Long courseId;

    @Column(name = "teacher_id", nullable = false)
    private Long teacherId;
}
