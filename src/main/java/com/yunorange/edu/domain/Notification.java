package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/**
 * 站内通知表（对应功能 NOTICE-01/02）。
 *
 * <p>三类触发场景：</p>
 * <ul>
 *   <li>学生提交异动申请 → 通知辅导員与院系教务；</li>
 *   <li>辅导员通过 → 通知院系教务；院系教务终审 → 通知学生与辅导员；</li>
 *   <li>批量生成学业预警 → 通知学生与辅导员。</li>
 * </ul>
 */
@Entity
@Table(name = "notification")
@Getter
@Setter
@NoArgsConstructor
public class Notification {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /** 接收人（sys_user.id） */
    @Column(name = "receiver_user_id", nullable = false)
    private Long receiverUserId;

    /** CHANGE_SUBMITTED / CHANGE_TEACHER_PASSED / CHANGE_RESULT / WARNING */
    @Column(nullable = false, length = 30)
    private String type;

    @Column(nullable = false, length = 120)
    private String title;

    @Column(length = 500)
    private String content;

    /** 关联对象类型：CHANGE / WARNING */
    @Column(name = "ref_type", length = 20)
    private String refType;

    @Column(name = "ref_id")
    private Long refId;

    @Column(name = "is_read", nullable = false)
    private Integer isRead = 0;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
