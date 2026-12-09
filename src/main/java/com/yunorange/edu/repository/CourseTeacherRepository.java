package com.yunorange.edu.repository;

import com.yunorange.edu.domain.CourseTeacher;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

/** 课程—任课教师关联仓储。 */
public interface CourseTeacherRepository extends JpaRepository<CourseTeacher, Long> {

    List<CourseTeacher> findByTeacherId(Long teacherId);

    Optional<CourseTeacher> findByCourseId(Long courseId);
}
