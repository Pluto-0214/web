package com.yunorange.edu.repository;

import com.yunorange.edu.domain.ChangeAttachment;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface ChangeAttachmentRepository extends JpaRepository<ChangeAttachment, Long> {

    List<ChangeAttachment> findByChangeIdOrderByUploadedAtAsc(Long changeId);
}
