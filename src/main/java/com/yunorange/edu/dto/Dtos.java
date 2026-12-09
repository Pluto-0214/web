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

    /** 登录成功返回：令牌 + 用户信息（含前端菜单所需的权限码） */
    public record LoginResponse(String token, UserInfo user) {
    }

    public record UserInfo(Long id, String username, String realName, String roleCode,
                           String roleName, List<String> permissions) {
    }

    /* ==================== 用户管理 ==================== */

    /** 用户管理列表行（不返回密码） */
    public record UserRow(Long id, String username, String realName, String roleCode, String roleName,
                          Integer status, Integer failCount, String lockUntil, String createdAt) {
    }

    /** 修改角色 / 启停用 */
    public record UserUpdate(String roleCode, Integer status) {
    }

    /* ==================== 学籍 ==================== */

    /** 列表行：把 Student 与外键表的名字摊平，前端表格直接渲染 */
    public record StudentRow(Long id, String studentNo, String name, String gender,
                             Long classId, String className, String majorName, String deptName,
                             Integer enrollYear, String status, String phone, String email) {
    }

    /** 学籍详情：基本信息 + 异动历史 + 学分进度 */
    public record StudentDetail(StudentRow base, List<StatusChangeRow> changes, CreditSummary credit) {
    }

    /** 新增/修改学籍的请求体 */
    public record StudentSaveRequest(String studentNo, String name, String gender, Long classId,
                                     Integer enrollYear, String status, String phone, String email) {
    }

    /* ==================== 学籍异动 ==================== */

    public record StatusChangeRow(Long id, Long studentId, String studentNo, String studentName,
                                  String className, String changeType, String reason, String status,
                                  String applyTime, String auditBy, String auditOpinion,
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
                                 Double score, Double gradePoint, Boolean pass, String semester, String examType) {
    }

    public record GraduationRow(Long id, Long studentId, String studentNo, String studentName,
                                String majorName, Integer grade, String result, String failReason,
                                Double totalCredit, Double gpa, String auditTime) {
    }

    /* ==================== 预警 ==================== */

    public record WarningRow(Long id, Long studentId, String studentNo, String studentName,
                             String className, String semester, String warningType,
                             String detail, String status, String createdAt) {
    }

    /** 批量毕业预审的执行结果，用于前端弹窗展示 */
    public record BatchResult(String planName, int total, int pass, int fail) {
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
                           List<String> changeTypes, List<String> semesters) {
    }

    public record Option(Long id, String label, Long parentId) {
    }
}
