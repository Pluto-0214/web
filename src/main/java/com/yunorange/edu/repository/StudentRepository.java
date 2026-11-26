package com.yunorange.edu.repository;

import com.yunorange.edu.domain.Student;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;

import java.util.List;
import java.util.Optional;

/**
 * 学生仓储。
 * <p>继承 JpaSpecificationExecutor 是为了支持「条件不固定」的分页查询：
 * 页面上的关键字、班级、学籍状态可以任意组合，用 Specification 拼 where 条件最灵活。</p>
 */
public interface StudentRepository extends JpaRepository<Student, Long>, JpaSpecificationExecutor<Student> {

    Optional<Student> findByStudentNo(String studentNo);

    /** 学生本人的账号（sys_user.id）→ 学籍档案，用于「我的学籍」页 */
    Optional<Student> findByUserId(Long userId);

    List<Student> findByStatus(String status);

    long countByStatus(String status);

    List<Student> findByClassInfo_Major_IdAndEnrollYear(Long majorId, Integer enrollYear);
}
