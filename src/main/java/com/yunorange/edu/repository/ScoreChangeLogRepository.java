package com.yunorange.edu.repository;

import com.yunorange.edu.domain.ScoreChangeLog;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

/** 成绩修改留痕仓储。 */
public interface ScoreChangeLogRepository extends JpaRepository<ScoreChangeLog, Long> {

    List<ScoreChangeLog> findByScoreIdOrderByCreatedAtDesc(Long scoreId);

    List<ScoreChangeLog> findByStudentNoOrderByCreatedAtDesc(String studentNo);

    List<ScoreChangeLog> findTop200ByOrderByCreatedAtDesc();
}
