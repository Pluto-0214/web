package com.yunorange.edu.repository;

import com.yunorange.edu.domain.Major;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.util.List;

public interface MajorRepository extends JpaRepository<Major, Long> {

    @Query("select m from Major m join fetch m.dept order by m.id")
    List<Major> findAllWithDept();
}
