package com.yunorange.edu.repository;

import com.yunorange.edu.domain.Score;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;

import java.util.List;

public interface ScoreRepository extends JpaRepository<Score, Long>, JpaSpecificationExecutor<Score> {

    @Query("select s from Score s join fetch s.course where s.student.id = ?1 order by s.semester, s.course.courseNo")
    List<Score> findByStudentIdWithCourse(Long studentId);

    List<Score> findBySemester(String semester);

    /** 任课老师录分：某门课的全部成绩行（连同学生学号，便于展示） */
    @Query("select s from Score s join fetch s.student st join fetch s.course c where c.id = ?1 order by st.studentNo")
    List<Score> findByCourseIdWithStudent(Long courseId);

    java.util.Optional<Score> findByStudent_IdAndCourse_IdAndSemester(Long studentId, Long courseId, String semester);

    /** 新增成绩时检查同一学生/课程/学期/考试类型是否已有记录 */
    boolean existsByStudent_IdAndCourse_IdAndSemesterAndExamType(Long studentId, Long courseId, String semester, String examType);

    java.util.Optional<Score> findByStudent_IdAndCourse_IdAndSemesterAndExamType(
            Long studentId, Long courseId, String semester, String examType);

    /** 学生端学分/GPA 只看已发布的成绩 */
    @Query("select s from Score s join fetch s.course where s.student.id = ?1 and s.published = 1 order by s.semester, s.course.courseNo")
    List<Score> findByStudentIdWithCoursePublished(Long studentId);

    /** 预警生成只看某学期已发布的成绩 */
    List<Score> findBySemesterAndPublished(String semester, Integer published);

    /** 按课程 + 学期批量发布 / 取消发布：只更新状态确实需要变化的行（返回值=实际变更条数） */
    @org.springframework.data.jpa.repository.Modifying
    @Query("update Score s set s.published = ?3, s.publishedAt = current_timestamp where s.course.id = ?1 and s.semester = ?2 and (s.published is null or s.published <> ?3)")
    int updatePublished(Long courseId, String semester, Integer published);

    /** 删除学籍前检查引用 */
    long countByStudent_Id(Long studentId);

    /* ---------- 驾驶舱统计用的聚合查询：在数据库里算，别把 1000 行拉回内存 ---------- */

    long countByTotalScoreLessThan(double v);

    long countByTotalScoreBetween(double from, double to);

    long countByTotalScoreGreaterThanEqual(double v);

    /** 全系统加权 GPA：Σ(绩点 × 学分) / Σ学分，一条 SQL 完成 */
    @Query("select coalesce(sum(s.gradePoint * s.course.credit), 0), coalesce(sum(s.course.credit), 0) from Score s")
    List<Object[]> aggregateGpa();

    /** 下拉框用的学期列表（去重） */
    @Query("select distinct s.semester from Score s order by s.semester desc")
    List<String> findDistinctSemesters();
}
