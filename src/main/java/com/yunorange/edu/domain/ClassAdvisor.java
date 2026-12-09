package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/** 班级—辅导员关联：一个班一名辅导员，决定辅导员能看到哪些学生、审核哪些申请。 */
@Entity
@Table(name = "class_advisor")
@Getter
@Setter
@NoArgsConstructor
public class ClassAdvisor {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "class_id", nullable = false)
    private Long classId;

    @Column(name = "teacher_id", nullable = false)
    private Long teacherId;
}
