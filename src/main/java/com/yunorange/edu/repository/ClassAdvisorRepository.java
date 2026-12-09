package com.yunorange.edu.repository;

import com.yunorange.edu.domain.ClassAdvisor;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

/** 班级—辅导员关联仓储。 */
public interface ClassAdvisorRepository extends JpaRepository<ClassAdvisor, Long> {

    List<ClassAdvisor> findByTeacherId(Long teacherId);

    Optional<ClassAdvisor> findByClassId(Long classId);
}
