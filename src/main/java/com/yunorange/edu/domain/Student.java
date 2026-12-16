package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/**
 * 学生表（学籍档案主表）。
 * <p>整个系统的主线实体：学籍状态会被「异动审批通过」回写，
 * 学分与毕业审核都以 student 为统计主体。</p>
 */
@Entity
@Table(name = "student")
@Getter
@Setter
@NoArgsConstructor
public class Student {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /** 关联登录账号，可为空（不是每个学生都能登录系统） */
    @Column(name = "user_id")
    private Long userId;

    @Column(name = "student_no", nullable = false, unique = true, length = 20)
    private String studentNo;

    @Column(nullable = false, length = 50)
    private String name;

    @Column(nullable = false, length = 4)
    private String gender;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "class_id")
    private ClassInfo classInfo;

    @Column(name = "enroll_year", nullable = false)
    private Integer enrollYear;

    /** 学籍状态：在读 / 休学 / 转专业 / 退学 / 毕业 */
    @Column(nullable = false, length = 20)
    private String status = "在读";

    @Column(length = 20)
    private String phone;

    @Column(name = "id_card", length = 18)
    private String idCard;

    @Column(length = 255)
    private String address;

    @Column(name = "guardian_name", length = 50)
    private String guardianName;

    @Column(name = "guardian_phone", length = 20)
    private String guardianPhone;

    @Column(name = "photo_path", length = 255)
    private String photoPath;

    @Column(nullable = false)
    private Integer archived = 0;

    @Column(name = "archived_at")
    private LocalDateTime archivedAt;

    @Column(length = 64)
    private String email;
}
