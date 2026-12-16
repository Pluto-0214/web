package com.yunorange.edu.repository;

import com.yunorange.edu.domain.Course;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

/** 课程仓储。 */
public interface CourseRepository extends JpaRepository<Course, Long> {

    List<Course> findAllByOrderByIdAsc();

    java.util.Optional<Course> findByCourseNo(String courseNo);
}
