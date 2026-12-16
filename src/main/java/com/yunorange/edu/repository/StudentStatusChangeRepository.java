package com.yunorange.edu.repository;

import com.yunorange.edu.domain.StudentStatusChange;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;

import java.util.List;

public interface StudentStatusChangeRepository
        extends JpaRepository<StudentStatusChange, Long>, JpaSpecificationExecutor<StudentStatusChange> {

    long countByStatus(String status);

    long countByStudent_Id(Long studentId);

    @Query("select c from StudentStatusChange c join fetch c.student s join fetch s.classInfo where c.student.id = ?1 order by c.applyTime desc")
    List<StudentStatusChange> findByStudentIdWithStudent(Long studentId);

    List<StudentStatusChange> findByStatusIn(List<String> statuses);

    /** 判断某个学生是否已有「在途」单据（DRAFT 或 PENDING），用于阻止重复申请 */
    boolean existsByStudent_IdAndStatusIn(Long studentId, List<String> statuses);

    /** 删除教师前的引用检查：是否作为辅导员/教务审核人出现在异动记录里 */
    boolean existsByTeacherAuditor(String teacherAuditor);

    boolean existsByAuditBy(String auditBy);
}
