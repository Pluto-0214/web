package com.yunorange.edu.repository;

import com.yunorange.edu.domain.StudentArchive;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface StudentArchiveRepository extends JpaRepository<StudentArchive, Long> {

    List<StudentArchive> findByStudentIdOrderByArchivedAtDesc(Long studentId);
}
