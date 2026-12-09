package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/**
 * 教师表。两类教师共用一张表，用 {@code type} 区分：
 * <ul>
 *   <li>{@code COURSE} 任课老师：按课程生成，只能录入自己课程的成绩，看不到学生档案；</li>
 *   <li>{@code COUNSELOR} 辅导员：绑定班级，可查看本班学生档案与成绩，并审核本班学生的异动申请。</li>
 * </ul>
 */
@Entity
@Table(name = "teacher")
@Getter
@Setter
@NoArgsConstructor
public class Teacher {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /** 工号，同时作为登录账号：142800001 起顺序分配 */
    @Column(name = "teacher_no", nullable = false, unique = true, length = 20)
    private String teacherNo;

    @Column(nullable = false, length = 50)
    private String name;

    @Column(length = 4)
    private String gender;

    /** COURSE=任课老师 / COUNSELOR=辅导员 */
    @Column(nullable = false, length = 20)
    private String type;

    @Column(length = 30)
    private String title;

    @Column(name = "dept_id")
    private Long deptId;

    @Column(length = 20)
    private String phone;

    @Column(nullable = false)
    private Integer status = 1;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
