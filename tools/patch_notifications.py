# -*- coding: utf-8 -*-
"""异动通知严格按流程：
- 学生提交 → 只通知本班辅导员 + 通知学生本人（待辅导员审核）
- 辅导员通过 → 只通知教务（按学生院系过滤）+ 通知学生本人（待院系教务终审）
- 辅导员驳回 → 只通知学生本人（含驳回意见）
- 院系教务终审 → 通知学生与辅导员（结果）
- 归档 → 通知学生本人
"""
import io

BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu\service"
LOG = []


def rd(name):
    return io.open(BASE + "\\" + name, encoding="utf-8").read()


def wr(name, s):
    io.open(BASE + "\\" + name, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ==================== NotificationService ====================
s = rd("NotificationService.java")
s = rep(s, """ *   <li>学生提交异动 → 通知本班辅导员 + 全部院系教务；</li>
 *   <li>辅导员通过 → 通知全部院系教务；</li>
 *   <li>院系教务终审（通过/驳回）→ 通知学生本人 + 本班辅导员；</li>
 *   <li>生成学业预警 → 通知学生本人 + 本班辅导员。</li>""",
""" *   <li>学生提交异动 → 只通知本班辅导员（院系教务不提醒）；</li>
 *   <li>辅导员通过 → 只通知院系教务（有该学生院系范围的教务账号）；</li>
 *   <li>辅导员驳回 → 只通知学生本人；</li>
 *   <li>院系教务终审（通过/驳回）→ 通知学生本人 + 本班辅导员；</li>
 *   <li>归档 → 通知学生本人；</li>
 *   <li>每一个审批状态变化都会单独通知学生本人。</li>
 *   <li>生成学业预警 → 通知学生本人 + 本班辅导员。</li>""", "NotificationService 注释")

s = rep(s, """    /** 学生提交异动 → 辅导员 + 院系教务 */
    @Transactional
    public void changeSubmitted(String studentName, String changeType, Long changeId,
                                Long counselorUserId, String content) {
        push(counselorUserId, CHANGE_SUBMITTED, studentName + " 提交了" + changeType + "申请",
                content, "CHANGE", changeId);
        pushAllAffairs(CHANGE_SUBMITTED, studentName + " 提交了" + changeType + "申请", content, changeId);
    }

    /** 辅导员通过 → 院系教务 */
    @Transactional
    public void changeTeacherPassed(String studentName, String changeType, Long changeId, String content) {
        pushAllAffairs(CHANGE_TEACHER_PASSED, studentName + " 的" + changeType + "申请已由辅导员通过",
                content, changeId);
    }""",
"""    /** 学生提交异动 → 只通知本班辅导员（院系教务等辅导员审核通过后再提醒） */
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
    }""", "changeSubmitted/changeTeacherPassed/changeProgress")

s = rep(s, """    /** 通用推送：给全部院系教务 */
    @Transactional
    public void notifyAllAffairs(String type, String title, String content, String refType, Long refId) {
        for (SysUser u : userRepository.findByRoleCode("AFFAIRS")) {
            push(u.getId(), type, title, content, refType, refId);
        }
    }""",
"""    /** 通用推送：给全部院系教务 */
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
    }""", "notifyAllAffairs 院系过滤")

s = rep(s, """    private void pushAllAffairs(String type, String title, String content, Long refId) {
        for (SysUser u : userRepository.findByRoleCode("AFFAIRS")) {
            push(u.getId(), type, title, content, "CHANGE", refId);
        }
    }""",
"""    private void pushAllAffairs(String type, String title, String content, Long refId, Long deptId) {
        for (SysUser u : userRepository.findByRoleCode("AFFAIRS")) {
            if (deptId == null || u.getDeptId() == null || deptId.equals(u.getDeptId())) {
                push(u.getId(), type, title, content, "CHANGE", refId);
            }
        }
    }""", "pushAllAffairs 院系过滤")
wr("NotificationService.java", s)

# ==================== StatusChangeService ====================
s = rd("StatusChangeService.java")
s = rep(s, """    /** 学生提交：DRAFT → PENDING_TEACHER，同时通知辅导员与院系教务 */""",
"""    /** 学生提交：DRAFT → PENDING_TEACHER，只提醒当前环节的审核人，并同步告知学生 */""", "submit 注释")

s = rep(s, """        Student s = c.getStudent();
        if (teacherStage) {
            Long counselorUserId = teacherService.counselorUserIdOfClass(s.getClassInfo().getId());
            notificationService.changeSubmitted(s.getName(), c.getChangeType(), c.getId(), counselorUserId,
                    "申请原因：" + c.getReason() + "。请辅导员先在「异动审批」中审核，再提交院系教务终审。");
        } else {
            notificationService.notifyAllAffairs("CHANGE_SUBMITTED", s.getName() + " 提交了" + c.getChangeType() + "申请",
                    "申请原因：" + c.getReason() + "。请在「异动审批」中终审。", "CHANGE", c.getId());
        }
        return toRow(c);""",
"""        Student s = c.getStudent();
        Long studentUserId = studentUserId(s);
        Long deptId = s.getClassInfo().getMajor().getDept().getId();
        if (teacherStage) {
            // 当前环节是辅导员：只通知本班辅导员，院系教务此时不提醒
            Long counselorUserId = teacherService.counselorUserIdOfClass(s.getClassInfo().getId());
            notificationService.changeSubmitted(s.getName(), c.getChangeType(), c.getId(), counselorUserId,
                    "申请原因：" + c.getReason() + "。请辅导员先在「异动审批」中审核，再提交院系教务终审。");
            notificationService.changeProgress(studentUserId, NotificationService.CHANGE_SUBMITTED,
                    "你的" + c.getChangeType() + "申请已提交，等待辅导员审核",
                    "当前状态：待辅导员审核。辅导员审核通过或驳回后会再次通知你。", c.getId());
        } else {
            // 审批流配置关闭了辅导员环节：直接进入院系教务，只通知教务 + 学生
            notificationService.notifyAllAffairs("CHANGE_SUBMITTED", s.getName() + " 提交了" + c.getChangeType() + "申请",
                    "申请原因：" + c.getReason() + "。请在「异动审批」中终审。", "CHANGE", c.getId(), deptId);
            notificationService.changeProgress(studentUserId, NotificationService.CHANGE_SUBMITTED,
                    "你的" + c.getChangeType() + "申请已提交，等待院系教务终审",
                    "当前状态：待院系教务终审（辅导员审核环节已关闭）。", c.getId());
        }
        return toRow(c);""", "submit 通知")

s = rep(s, """        Student s = c.getStudent();
        if ("APPROVED".equals(result)) {
            notificationService.changeTeacherPassed(s.getName(), c.getChangeType(), c.getId(),
                    "辅导员 " + auditor + " 已通过，请院系教务在「异动审批」中终审。");
        } else {
            Long counselorUserId = teacherService.counselorUserIdOfClass(classId);
            notificationService.changeResult(s.getName(), c.getChangeType(), "被辅导员驳回", c.getId(),
                    studentUserId(s), counselorUserId, "驳回意见：" + req.opinion());
        }
        return toRow(c);""",
"""        Student s = c.getStudent();
        Long studentUserId = studentUserId(s);
        Long deptId = s.getClassInfo().getMajor().getDept().getId();
        if ("APPROVED".equals(result)) {
            // 辅导员通过后才通知院系教务终审
            notificationService.changeTeacherPassed(s.getName(), c.getChangeType(), c.getId(),
                    "辅导员 " + auditor + " 已通过，请院系教务在「异动审批」中终审。", deptId);
            notificationService.changeProgress(studentUserId, NotificationService.CHANGE_TEACHER_PASSED,
                    "你的" + c.getChangeType() + "申请已通过辅导员审核，等待院系教务终审",
                    "当前状态：待院系教务终审。院系教务终审后会再次通知你。", c.getId());
        } else {
            // 辅导员驳回：只通知学生本人，不需要提醒其他审核人
            notificationService.changeProgress(studentUserId, NotificationService.CHANGE_RESULT,
                    "你的" + c.getChangeType() + "申请被辅导员驳回",
                    "驳回意见：" + req.opinion(), c.getId());
        }
        return toRow(c);""", "teacherAudit 通知")

s = rep(s, """        c.setStatus("ARCHIVED");
        c.setArchiveTime(LocalDateTime.now());
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);
        return toRow(c);
    }""",
"""        c.setStatus("ARCHIVED");
        c.setArchiveTime(LocalDateTime.now());
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);
        Student s = c.getStudent();
        notificationService.changeProgress(studentUserId(s), NotificationService.CHANGE_RESULT,
                "你的" + c.getChangeType() + "申请已归档",
                "当前状态：已归档，异动流程结束。", c.getId());
        return toRow(c);
    }""", "archive 通知")
wr("StatusChangeService.java", s)

io.open(r"D:\JavaClass\Final_Project\tools\_patch_notice_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
