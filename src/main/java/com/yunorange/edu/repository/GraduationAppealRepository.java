package com.yunorange.edu.repository;

import com.yunorange.edu.domain.GraduationAppeal;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface GraduationAppealRepository extends JpaRepository<GraduationAppeal, Long> {

    List<GraduationAppeal> findByStudentIdOrderByCreatedAtDesc(Long studentId);

    Page<GraduationAppeal> findAllByOrderByCreatedAtDesc(Pageable pageable);

    Page<GraduationAppeal> findByStatusOrderByCreatedAtDesc(String status, Pageable pageable);

    boolean existsByAuditIdAndStudentIdAndStatusIn(Long auditId, Long studentId, List<String> statuses);
}
