package com.yunorange.edu.dto;

import java.util.List;

/**
 * 前后端交互用的数据传输对象（DTO）。
 * <p>这里刻意不用实体类直接返回：实体带着 JPA 关联关系，直接序列化会触发懒加载异常，
 * 也容易把 password 之类的敏感字段带出去。用 record 定义扁平 DTO，字段即契约。</p>
 */
public final class Dtos {

    private Dtos() {
    }

    /* ==================== 认证 ==================== */

    /** 登录请求体，对应 API-01 */
    public record LoginRequest(String username, String password) {
    }

    /** 登录成功返回：令牌 + 用户信息（含前端菜单所需的权限码与首登改密标记） */
    public record LoginResponse(String token, UserInfo user) {
    }

    public record UserInfo(Long id, String username, String realName, String roleCode,
                           String roleName, List<String> permissions, Boolean mustChangePassword) {
    }

    /** 修改密码（首次登录注册 / 后续自助修改） */
    public record ChangePasswordRequest(String oldPassword, String newPassword) {
    }

    /** 忘记密码：申请验证码 */
    public record ForgotRequest(String username) {
    }

    /** 忘记密码：验证码申请结果（演示环境直接返回验证码，生产环境应改为短信/邮件发送） */
    public record ForgotCodeResponse(String username, String maskedPhone, String demoCode,
                                     int expiresInSeconds, long resendAfterSeconds) {
    }

    /** 忘记密码：验证码 + 新密码 */
    public record ResetPasswordRequest(String username, String code, String newPassword) {
    }

    /** 批量导入结果：总数 / 成功 / 失败 + 失败原因 */
    public record ImportResult(int total, int success, int failed, List<String> errors) {
    }

    /** 操作日志行（管理员审计用） */
    public record LogRow(Long id, String username, String action, String detail, String ip, String createdAt) {
    }

    /** 成绩修改留痕行 */
    public record ScoreLogRow(Long id, Long scoreId, String studentNo, String courseName, String semester,
                              Double oldScore, Double newScore, String action, String operator, String createdAt) {
    }

    /** 新增成绩行（转专业补修、重修等没有原始成绩记录时用） */
    public record ScoreCreateRequest(Long courseId, String studentNo, String semester,
                                     Double totalScore, String examType) {
    }

    /* ==================== 用户管理 ==================== */

    /** 用户管理列表行（不返回密码） */
    public record UserRow(Long id, String username, String realName, String roleCode, String roleName,
                          Integer status, Integer failCount, String lockUntil, String createdAt,
                          Long deptId, String deptName, String classNames) {
    }

    /** 辅导员管理班级分配行 */
    public record CounselorClassRow(Long id, String className, String majorName, String deptName,
                                    Integer grade, Integer studentCount, Boolean managed) {
    }

    /** 分配辅导员管理班级 */
    public record ClassAssignRequest(java.util.List<Long> classIds) {
    }

    /** 我的信息：管理班级 */
    public record ProfileClassRow(Long id, String className, String majorName, String deptName,
                                  Integer grade, Integer studentCount) {
    }

    /** 我的信息：任教课程 */
    public record ProfileCourseRow(Long id, String courseNo, String courseName, Double credit) {
    }

    /** 我的信息：当前登录人的身份与归属 */
    public record ProfileInfo(String username, String realName, String roleCode, String roleName,
                              String deptName, String teacherNo, String teacherType, String title,
                              String phone, String studentNo, String className, String majorName,
                              java.util.List<ProfileClassRow> classes,
                              java.util.List<ProfileCourseRow> courses) {
    }

    /** 修改角色 / 启停用 / 调整院系 */
    public record UserUpdate(String roleCode, Integer status, Long deptId) {
    }

    /** 新增用户账号 */
    public record UserCreate(String username, String realName, String roleCode, Long deptId) {
    }

    /** 角色行（RBAC 三表） */
    public record RoleRow(String roleCode, String roleName, String description, List<String> permissions) {
    }

    /** 权限行 */
    public record PermissionRow(String code, String name, String module) {
    }

    /** 审批环节行 */
    public record ApprovalStageRow(String stageCode, Integer seq, String stageName, String roleCodes,
                                   Integer enabled) {
    }

    /* ==================== 教师 ==================== */

    /** 教师列表行：带所教课程 / 所带班级，便于管理员核对 */
    public record TeacherRow(Long id, String teacherNo, String name, String gender, String type,
                             String typeName, String title, String deptName, String phone,
                             Integer status, String createdAt, List<String> courses, List<String> classes) {
    }

    /** 新增教师：工号由后端按 142800001 顺延自动生成 */
    public record TeacherSave(String name, String gender, String type, String title,
                              Long deptId, String phone) {
    }

    /* ==================== 成绩录入 ==================== */

    /** 任课老师的录分行：只给学号与分数，不含姓名/班级/联系方式（对应「看不到学生信息」） */
    public record ScoreEntryRow(Long scoreId, Long courseId, String courseName, String studentNo,
                                String semester, Double totalScore, Double gradePoint, Integer isPass,
                                Integer published) {
    }

    /** 发布/取消发布请求 */
    public record PublishRequest(Long courseId, String semester, Boolean published) {
    }

    /** 单条成绩保存：传总评，绩点与是否通过与学分口径一致由后端重算 */
    public record ScoreSaveRequest(Long scoreId, Double totalScore) {
    }

    /** 辅导员/教务查看成绩：带学生姓名与班级 */
    public record ScoreViewRow(Long scoreId, String studentNo, String studentName, String className,
                               String courseNo, String courseName, String semester,
                               Double totalScore, Double gradePoint, Integer isPass, Integer published) {
    }

    /* ==================== 通知 ==================== */

    public record NotificationRow(Long id, String type, String title, String content,
                                  String refType, Long refId, Integer isRead, String createdAt) {
    }

    public record NotificationSummary(long unread, List<NotificationRow> records) {
    }

    /* ==================== 学籍 ==================== */

    /** 列表行：把 Student 与外键表的名字摊平，前端表格直接渲染 */
    public record StudentRow(Long id, String studentNo, String name, String gender,
                             Long classId, String className, String majorName, String deptName,
                             Integer enrollYear, String status, String phone, String email,
                             String idCard, String address, String guardianName, String guardianPhone,
                             String photoUrl, Integer archived, Boolean deletable) {
    }

    /** 学生归档记录 */
    public record StudentArchiveRow(Long id, String archiveType, String reason, String archivedBy,
                                    String archivedAt) {
    }

    public record StudentArchiveRequest(String archiveType, String reason) {
    }

    /** 附件行 */
    public record AttachmentRow(Long id, String fileName, Long fileSize, String contentType,
                                String uploadedBy, String uploadedAt) {
    }

    /** 照片文件 */
    public record PhotoFile(String contentType, byte[] bytes) {
    }

    /** 学籍详情：基本信息 + 异动历史 + 学分进度 */
    public record StudentDetail(StudentRow base, List<StatusChangeRow> changes, CreditSummary credit,
                                List<StudentArchiveRow> archives) {
    }

    /** 新增/修改学籍的请求体 */
    public record StudentSaveRequest(String studentNo, String name, String gender, Long classId,
                                     Integer enrollYear, String status, String phone, String email,
                                     String idCard, String address, String guardianName, String guardianPhone) {
    }

    /* ==================== 学籍异动 ==================== */

    public record StatusChangeRow(Long id, Long studentId, String studentNo, String studentName,
                                  String className, String changeType, String reason, String status,
                                  String applyTime, String teacherAuditor, String teacherOpinion,
                                  String teacherAuditTime, String auditBy, String auditOpinion,
                                  String auditTime, String archiveTime, Integer version) {
    }

    public record StatusChangeApply(Long studentId, String changeType, String reason) {
    }

    /** 审核请求：result = APPROVED / REJECTED；opinion 驳回时必填；version 用于乐观锁 */
    public record AuditRequest(String result, String opinion, Integer version) {
    }

    /* ==================== 学分与毕业 ==================== */

    public record CreditSummary(Long studentId, String studentName, String majorName, Integer grade,
                                double earnedCredit, double requiredCredit, double earnedRequired,
                                double requiredRequired, double percent, double gpa,
                                List<CourseScoreRow> courses) {
    }

    public record CourseScoreRow(String courseNo, String courseName, double credit, String courseType,
                                 Double score, Double gradePoint, Boolean pass, String semester, String examType,
                                 Boolean pending) {
    }

    public record GraduationRow(Long id, Long studentId, String studentNo, String studentName,
                                String majorName, Integer grade, String result, String failReason,
                                Double totalCredit, Double gpa, String auditTime,
                                String auditMode, String auditor, String auditNote) {
    }

    /* ==================== 预警 ==================== */

    public record WarningRow(Long id, Long studentId, String studentNo, String studentName,
                             String className, String semester, String warningType,
                             String detail, String status, String handledBy, String handledAt,
                             String handleNote, String createdAt) {
    }

    /** 批量毕业预审的执行结果，用于前端弹窗展示 */
    public record BatchResult(String planName, int total, int pass, int fail, int skipped) {
    }

    /** 手动毕业审核：按学号核对是否达到毕业要求 */
    public record GraduationCheckPreview(Long studentId, String studentNo, String studentName,
                                         String majorName, Integer grade, String planName,
                                         Double requiredCredit, Double earnedCredit,
                                         Double earnedRequired, Double requiredRequired,
                                         Double electiveRequired, Double electiveEarned,
                                         Double gpa, Double minGpa,
                                         String autoResult, String autoReason,
                                         String latestResult, String latestAuditTime,
                                         Integer archived) {
    }

    /** 手动毕业审核提交 */
    public record GraduationManualRequest(String studentNo, String result, String reason) {
    }

    /* ==================== 驾驶舱 ==================== */

    /** 驾驶舱数据结构：KPI + 5 组图表数据 */
    public record DashboardData(long studentTotal, long inSchool, long suspended, long transferred,
                                long pendingChanges, long warningOpen, long graduationPass,
                                long graduationFail, double graduationPassRate, double avgGpa,
                                List<NameValue> statusDistribution, List<NameValue> changeTrend,
                                List<NameValue> scoreDistribution, List<NameValue> majorDistribution,
                                List<NameValue> gradeDistribution) {
    }

    public record NameValue(String name, double value) {
    }

    /* ==================== 公共下拉数据 ==================== */

    public record MetaData(List<Option> depts, List<Option> majors, List<Option> classes,
                           List<String> changeTypes, List<String> semesters, List<Option> courses) {
    }

    /** 系统配置行 */
    public record SettingRow(String key, String value, String description) {
    }

    /** 毕业预审申诉行 */
    public record GraduationAppealRow(Long id, Long auditId, Long studentId, String studentNo,
                                      String studentName, String reason, String status, String reply,
                                      String createdAt, String handledBy, String handledAt) {
    }

    public record GraduationAppealRequest(Long auditId, String reason) {
    }

    public record AppealHandleRequest(String status, String reply) {
    }

    public record Option(Long id, String label, Long parentId) {
    }
}
