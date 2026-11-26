package com.yunorange.edu.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/**
 * 专业表：n:1 关联院系。
 * <p>注意 @ManyToOne 使用 LAZY：查专业列表时不会连带把院系、班级全查出来，
 * 需要名字时在 Service 的事务内再取（这也是本项目把实体转 DTO 放在事务里做的原因）。</p>
 */
@Entity
@Table(name = "major")
@Getter
@Setter
@NoArgsConstructor
public class Major {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "major_code", nullable = false, unique = true, length = 20)
    private String majorCode;

    @Column(name = "major_name", nullable = false, length = 50)
    private String majorName;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "dept_id")
    private Department dept;

    /** 学制（年） */
    @Column(nullable = false)
    private Integer duration = 4;
}
