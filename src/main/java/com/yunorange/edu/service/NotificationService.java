package com.yunorange.edu.service;

import com.yunorange.edu.common.BusinessException;
import com.yunorange.edu.domain.Notification;
import com.yunorange.edu.domain.SysUser;
import com.yunorange.edu.dto.Dtos;
import com.yunorange.edu.repository.NotificationRepository;
import com.yunorange.edu.repository.SysUserRepository;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;

/**
 * 站内通知服务（对应功能 NOTICE-01/02）。
 *
 * <p>通知由业务事件触发，不单独建消息队列：</p>
 * <ul>
 *   <li>学生提交异动 → 只通知本班辅导员（院系教务不提醒）；</li>
 *   <li>辅导员通过 → 只通知院系教务（有该学生院系范围的教务账号）；</li>
 *   <li>辅导员驳回 → 只通知学生本人；</li>
 *   <li>院系教务终审（通过/驳回）→ 通知学生本人 + 本班辅导员；</li>
 *   <li>归档 → 通知学生本人；</li>
 *   <li>每一个审批状态变化都会单独通知学生本人。</li>
 *   <li>生成学业预警 → 通知学生本人 + 本班辅导员。</li>
 * </ul>
 */
@Service
public class NotificationService {

    private static final DateTimeFormatter TIME_FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");

    public static final String CHANGE_SUBMITTED = "CHANGE_SUBMITTED";
    public static final String CHANGE_TEACHER_PASSED = "CHANGE_TEACHER_PASSED";
    public static final String CHANGE_RESULT = "CHANGE_RESULT";
    public static final String WARNING = "WARNING";
    public static final String SCORE_PUBLISHED = "SCORE_PUBLISHED";

    private final NotificationRepository notificationRepository;
    private final SysUserRepository userRepository;
    private final CurrentUser currentUser;

    public NotificationService(NotificationRepository notificationRepository,
                               SysUserRepository userRepository,
                               CurrentUser currentUser) {
        this.notificationRepository = notificationRepository;
        this.userRepository = userRepository;
        this.currentUser = currentUser;
    }

    /* ==================== 对外接口 ==================== */

    @Transactional(readOnly = true)
    public Dtos.NotificationSummary my(int page, int size, Boolean unreadOnly) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 50);
        Long uid = currentUser.id();

        Page<Notification> data = Boolean.TRUE.equals(unreadOnly)
                ? notificationRepository.findByReceiverUserIdAndIsReadOrderByCreatedAtDesc(uid, 0,
                        PageRequest.of(safePage - 1, safeSize))
                : notificationRepository.findByReceiverUserIdOrderByCreatedAtDesc(uid,
                        PageRequest.of(safePage - 1, safeSize));

        long unread = notificationRepository.countByReceiverUserIdAndIsRead(uid, 0);
        List<Dtos.NotificationRow> rows = data.getContent().stream().map(this::toRow).toList();
        return new Dtos.NotificationSummary(unread, rows);
    }

    @Transactional
    public void markRead(Long id) {
        Notification n = notificationRepository.findByIdAndReceiverUserId(id, currentUser.id())
                .orElseThrow(() -> new BusinessException(404, "通知不存在"));
        n.setIsRead(1);
        notificationRepository.save(n);
    }

    @Transactional
    public int markAllRead() {
        Long uid = currentUser.id();
        List<Notification> list = notificationRepository
                .findByReceiverUserIdOrderByCreatedAtDesc(uid, PageRequest.of(0, 200))
                .getContent();
        int n = 0;
        for (Notification item : list) {
            if (item.getIsRead() == null || item.getIsRead() == 0) {
                item.setIsRead(1);
                notificationRepository.save(item);
                n++;
            }
        }
        return n;
    }

    /* ==================== 供业务调用的推送方法 ==================== */

    /** 学生提交异动 → 只通知本班辅导员（院系教务等辅导员审核通过后再提醒） */
    @Transactional
    public void changeSubmitted(String studentName, String changeType, Long changeId,
                                Long counselorUserId, String content) {
        push(counselorUserId, CHANGE_SUBMITTED, studentName + " 提交了" + changeType + "申请",
                content, "CHANGE", changeId);
    }

    /** 辅导员通过 → 通知院系教务（只有一个学生院系范围的教务） */
    @Transactional
    public void changeTeacherPassed(String studentName, String changeType, Long changeId, String content,
                                    Long deptId) {
        pushAllAffairs(CHANGE_TEACHER_PASSED, studentName + " 的" + changeType + "申请已由辅导员通过",
                content, changeId, deptId);
    }

    /** 按审批进度通知学生本人（提交、辅导员通过/驳回、终审、归档） */
    @Transactional
    public void changeProgress(Long studentUserId, String type, String title, String content, Long changeId) {
        push(studentUserId, type, title, content, "CHANGE", changeId);
    }

    /** 院系教务终审 → 学生 + 辅导员 */
    @Transactional
    public void changeResult(String studentName, String changeType, String resultText, Long changeId,
                             Long studentUserId, Long counselorUserId, String content) {
        push(studentUserId, CHANGE_RESULT, "你的" + changeType + "申请" + resultText, content, "CHANGE", changeId);
        push(counselorUserId, CHANGE_RESULT, studentName + " 的" + changeType + "申请" + resultText,
                content, "CHANGE", changeId);
    }

    /** 学业预警 → 学生 + 辅导员 */
    @Transactional
    public void warning(String studentName, String warningText, Long warningId,
                        Long studentUserId, Long counselorUserId) {
        push(studentUserId, WARNING, "学业预警：" + warningText,
                "系统根据成绩或学分规则生成了学业预警，请及时联系辅导员处理。", "WARNING", warningId);
        push(counselorUserId, WARNING, studentName + " 触发学业预警",
                warningText + "，请关注该学生的学习情况。", "WARNING", warningId);
    }

    /** 院系教务发布成绩 → 通知学生本人（点击通知可进「我的学籍」查看） */
    @Transactional
    public void scorePublished(Long studentUserId, String courseName, String semester,
                               String scoreText, Long courseId) {
        push(studentUserId, SCORE_PUBLISHED, "成绩已发布：《" + courseName + "》" + semester,
                "你的《" + courseName + "》" + semester + " 成绩已发布：" + scoreText
                        + "。请前往「我的学籍」查看课程成绩。",
                "SCORE", courseId);
    }

    /** 通用推送：给单个账号 */
    @Transactional
    public void notifyUser(Long userId, String type, String title, String content, String refType, Long refId) {
        push(userId, type, title, content, refType, refId);
    }

    /** 通用推送：给全部院系教务 */
    @Transactional
    public void notifyAllAffairs(String type, String title, String content, String refType, Long refId) {
        for (SysUser u : userRepository.findByRoleCode("AFFAIRS")) {
            push(u.getId(), type, title, content, refType, refId);
        }
    }

    /** 通用推送：给院系教务，但只发给不限院系或属于该院系的教务 */
    @Transactional
    public void notifyAllAffairs(String type, String title, String content, String refType, Long refId,
                                 Long deptId) {
        for (SysUser u : userRepository.findByRoleCode("AFFAIRS")) {
            if (deptId == null || u.getDeptId() == null || deptId.equals(u.getDeptId())) {
                push(u.getId(), type, title, content, refType, refId);
            }
        }
    }

    /* ==================== 内部实现 ==================== */

    private void pushAllAffairs(String type, String title, String content, Long refId, Long deptId) {
        for (SysUser u : userRepository.findByRoleCode("AFFAIRS")) {
            if (deptId == null || u.getDeptId() == null || deptId.equals(u.getDeptId())) {
                push(u.getId(), type, title, content, "CHANGE", refId);
            }
        }
    }

    private void push(Long receiverUserId, String type, String title, String content,
                      String refType, Long refId) {
        if (receiverUserId == null) {
            return;
        }
        Notification n = new Notification();
        n.setReceiverUserId(receiverUserId);
        n.setType(type);
        n.setTitle(truncate(title, 118));
        n.setContent(truncate(content, 480));
        n.setRefType(refType);
        n.setRefId(refId);
        n.setIsRead(0);
        notificationRepository.save(n);
    }

    private Dtos.NotificationRow toRow(Notification n) {
        return new Dtos.NotificationRow(n.getId(), n.getType(), n.getTitle(), n.getContent(),
                n.getRefType(), n.getRefId(), n.getIsRead(),
                n.getCreatedAt() == null ? null : TIME_FMT.format(n.getCreatedAt()));
    }

    private static String truncate(String s, int max) {
        if (s == null) return null;
        return s.length() <= max ? s : s.substring(0, max);
    }

    /** 供 Service 层查询「某班级的辅导员账号 id」 */
    @Transactional(readOnly = true)
    public List<Long> userIdsOfRole(String roleCode) {
        List<Long> ids = new ArrayList<>();
        for (SysUser u : userRepository.findByRoleCode(roleCode)) {
            ids.add(u.getId());
        }
        return ids;
    }
}
