package com.yunorange.edu.repository;

import com.yunorange.edu.domain.Teacher;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;

import java.util.List;
import java.util.Optional;

/** 教师仓储。 */
public interface TeacherRepository extends JpaRepository<Teacher, Long>, JpaSpecificationExecutor<Teacher> {

    Optional<Teacher> findByTeacherNo(String teacherNo);

    boolean existsByTeacherNo(String teacherNo);

    List<Teacher> findByTypeOrderByTeacherNo(String type);

    /** 取当前最大工号，用于「新增教师」自动顺延编号 */
    @Query("select max(t.teacherNo) from Teacher t")
    String findMaxTeacherNo();
}
