package com.yunorange.edu.domain;

import jakarta.persistence.*;

/**
 * 异动审批环节配置（可开关、可配参与角色）。
 * 目前有 TEACHER（辅导员审核）与 AFFAIRS（院系教务终审）两个环节：
 * TEACHER 关闭时，学生提交后直接进入待院系教务终审。
 */
@Entity
@Table(name = "approval_stage")
public class ApprovalStage {

    @Id
    @Column(name = "stage_code", length = 20)
    private String stageCode;

    @Column(nullable = false)
    private Integer seq;

    @Column(name = "stage_name", nullable = false, length = 50)
    private String stageName;

    /** 可处理该环节的角色，逗号分隔，如 COUNSELOR 或 ADMIN,AFFAIRS */
    @Column(name = "role_codes", nullable = false, length = 120)
    private String roleCodes;

    @Column(nullable = false)
    private Integer enabled = 1;

    public String getStageCode() { return stageCode; }
    public void setStageCode(String stageCode) { this.stageCode = stageCode; }
    public Integer getSeq() { return seq; }
    public void setSeq(Integer seq) { this.seq = seq; }
    public String getStageName() { return stageName; }
    public void setStageName(String stageName) { this.stageName = stageName; }
    public String getRoleCodes() { return roleCodes; }
    public void setRoleCodes(String roleCodes) { this.roleCodes = roleCodes; }
    public Integer getEnabled() { return enabled; }
    public void setEnabled(Integer enabled) { this.enabled = enabled; }
}
