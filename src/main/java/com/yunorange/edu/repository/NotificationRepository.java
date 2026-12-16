package com.yunorange.edu.repository;

import com.yunorange.edu.domain.Notification;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

/** 通知仓储。 */
public interface NotificationRepository extends JpaRepository<Notification, Long> {

    Page<Notification> findByReceiverUserIdOrderByCreatedAtDesc(Long receiverUserId, Pageable pageable);

    Page<Notification> findByReceiverUserIdAndIsReadOrderByCreatedAtDesc(Long receiverUserId, Integer isRead, Pageable pageable);

    long countByReceiverUserIdAndIsRead(Long receiverUserId, Integer isRead);

    java.util.Optional<Notification> findByIdAndReceiverUserId(Long id, Long receiverUserId);

    /** 删除账号时一并清掉它的站内通知 */
    void deleteByReceiverUserId(Long receiverUserId);
}
