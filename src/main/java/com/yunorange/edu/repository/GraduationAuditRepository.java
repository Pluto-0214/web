package com.yunorange.edu.repository;

import com.yunorange.edu.domain.GraduationAudit;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;

import java.util.List;

public interface GraduationAuditRepository
        extends JpaRepository<GraduationAudit, Long>, JpaSpecificationExecutor<GraduationAudit> {

    long countByResult(String result);

    List<GraduationAudit> findByStudent_IdOrderByAuditTimeDesc(Long studentId);

    long countByStudent_Id(Long studentId);

    @Modifying
    @Query("delete from GraduationAudit g where g.student.id in ?1")
    void deleteByStudentIds(List<Long> studentIds);
}
