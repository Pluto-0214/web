package com.yunorange.edu.domain;

import jakarta.persistence.*;

import java.time.LocalDateTime;

/** 学生归档记录（毕业 / 退学）：归档后学籍只读。 */
@Entity
@Table(name = "student_archive")
public class StudentArchive {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "student_id", nullable = false)
    private Long studentId;

    @Column(name = "archive_type", nullable = false, length = 20)
    private String archiveType;

    @Column(nullable = false, length = 255)
    private String reason;

    @Column(name = "archived_by", nullable = false, length = 50)
    private String archivedBy;

    @Column(name = "archived_at", nullable = false)
    private LocalDateTime archivedAt = LocalDateTime.now();

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public Long getStudentId() { return studentId; }
    public void setStudentId(Long studentId) { this.studentId = studentId; }
    public String getArchiveType() { return archiveType; }
    public void setArchiveType(String archiveType) { this.archiveType = archiveType; }
    public String getReason() { return reason; }
    public void setReason(String reason) { this.reason = reason; }
    public String getArchivedBy() { return archivedBy; }
    public void setArchivedBy(String archivedBy) { this.archivedBy = archivedBy; }
    public LocalDateTime getArchivedAt() { return archivedAt; }
    public void setArchivedAt(LocalDateTime archivedAt) { this.archivedAt = archivedAt; }
}
