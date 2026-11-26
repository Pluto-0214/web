package com.yunorange.edu.repository;

import com.yunorange.edu.domain.WarningRecord;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;

public interface WarningRecordRepository
        extends JpaRepository<WarningRecord, Long>, JpaSpecificationExecutor<WarningRecord> {

    long countByStatus(String status);

    long countByStudent_Id(Long studentId);

    boolean existsByStudent_IdAndSemesterAndWarningType(Long studentId, String semester, String type);

    @Modifying
    @Query("delete from WarningRecord w where w.semester = ?1")
    void deleteBySemester(String semester);
}
