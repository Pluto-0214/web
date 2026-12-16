package com.yunorange.edu.repository;

import com.yunorange.edu.domain.ApprovalStage;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface ApprovalStageRepository extends JpaRepository<ApprovalStage, String> {

    List<ApprovalStage> findAllByOrderBySeqAsc();
}
