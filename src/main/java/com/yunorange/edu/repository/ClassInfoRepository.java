package com.yunorange.edu.repository;

import com.yunorange.edu.domain.ClassInfo;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.util.List;

public interface ClassInfoRepository extends JpaRepository<ClassInfo, Long> {

    /**
     * join fetch 一次性把专业、院系带出来，避免「遍历 120 个学生、每人都发一条 SQL」的 N+1 问题。
     * 这是 JPA 项目最典型的性能坑，答辩时可以直接讲这一行。
     */
    @Query("select c from ClassInfo c join fetch c.major m join fetch m.dept order by c.grade desc, c.id")
    List<ClassInfo> findAllWithMajor();
}
