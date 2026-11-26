package com.yunorange.edu.repository;

import com.yunorange.edu.domain.TrainingPlan;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface TrainingPlanRepository extends JpaRepository<TrainingPlan, Long> {

    /** 属性路径里用下划线穿透关联对象：major.id → major_id */
    Optional<TrainingPlan> findByMajor_IdAndGrade(Long majorId, Integer grade);
}
