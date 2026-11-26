package com.yunorange.edu.repository;

import com.yunorange.edu.domain.PlanCourse;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.util.List;

public interface PlanCourseRepository extends JpaRepository<PlanCourse, Long> {

    @Query("select pc from PlanCourse pc join fetch pc.course where pc.plan.id = ?1 order by pc.semesterNo")
    List<PlanCourse> findByPlanIdWithCourse(Long planId);
}
