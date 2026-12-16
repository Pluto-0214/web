package com.yunorange.edu.repository;

import com.yunorange.edu.domain.PlanCourse;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.util.List;

public interface PlanCourseRepository extends JpaRepository<PlanCourse, Long> {

    @Query("select pc from PlanCourse pc join fetch pc.course where pc.plan.id = ?1 order by pc.semesterNo")
    List<PlanCourse> findByPlanIdWithCourse(Long planId);

    /** 至少被一个培养方案收录的课程（有学生修读的课程） */
    @Query("select distinct pc.course.id from PlanCourse pc")
    List<Long> findDistinctCourseIds();
}
