# -*- coding: utf-8 -*-
"""毕业审核：增加「手动审核」单个学生（院系教务按学号核对规则并给出结论，与系统判定不同需填说明，结果通知学生）。"""
import io

BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu"
FRONT = r"D:\JavaClass\Final_Project\frontend\src"
LOG = []


def rd(path):
    return io.open(path, encoding="utf-8").read()


def wr(path, s):
    io.open(path, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ---------- 迁移脚本 ----------
wr(r"D:\JavaClass\Final_Project\sql\09_upgrade_v8.sql", """-- =====================================================================
-- 云橙教务 · v8 升级脚本（毕业审核：手动审核字段）
-- 执行：mysql -uTAN -p --default-character-set=utf8mb4 edu_affairs < 09_upgrade_v8.sql
-- =====================================================================
USE edu_affairs;
SET NAMES utf8mb4;

ALTER TABLE graduation_audit
  ADD COLUMN audit_mode VARCHAR(10) NOT NULL DEFAULT 'AUTO' COMMENT 'AUTO=批量自动预审 MANUAL=人工审核',
  ADD COLUMN auditor    VARCHAR(50)  NULL COMMENT '人工审核人（真实姓名）',
  ADD COLUMN audit_note VARCHAR(255) NULL COMMENT '人工审核说明';
""")

# ---------- 实体 ----------
p = BASE + r"\domain\GraduationAudit.java"
s = rd(p)
s = rep(s, """    @Column(name = "audit_time", nullable = false)
    private LocalDateTime auditTime = LocalDateTime.now();
}""",
"""    @Column(name = "audit_time", nullable = false)
    private LocalDateTime auditTime = LocalDateTime.now();

    /** AUTO=批量自动预审，MANUAL=人工手动审核 */
    @Column(name = "audit_mode", nullable = false, length = 10)
    private String auditMode = "AUTO";

    /** 人工审核人（真实姓名） */
    @Column(length = 50)
    private String auditor;

    /** 人工审核说明 */
    @Column(name = "audit_note", length = 255)
    private String auditNote;
}""", "GraduationAudit 字段")
wr(p, s)

# ---------- DTO ----------
p = BASE + r"\dto\Dtos.java"
s = rd(p)
s = rep(s, """    public record GraduationRow(Long id, Long studentId, String studentNo, String studentName,
                                String majorName, Integer grade, String result, String failReason,
                                Double totalCredit, Double gpa, String auditTime) {
    }""",
"""    public record GraduationRow(Long id, Long studentId, String studentNo, String studentName,
                                String majorName, Integer grade, String result, String failReason,
                                Double totalCredit, Double gpa, String auditTime,
                                String auditMode, String auditor, String auditNote) {
    }""", "GraduationRow 扩展")
s = rep(s, """    public record BatchResult(String planName, int total, int pass, int fail) {
    }""",
"""    public record BatchResult(String planName, int total, int pass, int fail) {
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
    }""", "GraduationPreview/ManualRequest")
wr(p, s)

# ---------- Service ----------
p = BASE + r"\service\GraduationService.java"
s = rd(p)
s = rep(s, """            Dtos.CreditSummary cs = creditService.summary(s.getId());
            List<String> reasons = new ArrayList<>();

            if (cs.earnedCredit() < cs.requiredCredit()) {
                reasons.add("总学分不足（" + cs.earnedCredit() + "/" + cs.requiredCredit() + "）");
            }
            if (cs.earnedRequired() < cs.requiredRequired()) {
                reasons.add("必修学分不足（" + cs.earnedRequired() + "/" + cs.requiredRequired() + "）");
            }
            double needElective = plan.getElectiveCredit().doubleValue();
            double gotElective = Math.max(0, cs.earnedCredit() - cs.earnedRequired());
            if (gotElective < needElective) {
                reasons.add("选修学分不足（" + CreditService.round2(gotElective) + "/" + needElective + "）");
            }
            if (cs.gpa() < plan.getMinGpa().doubleValue()) {
                reasons.add("平均绩点不足（" + cs.gpa() + "/" + plan.getMinGpa() + "）");
            }
""",
"""            Dtos.CreditSummary cs = creditService.summary(s.getId());
            List<String> reasons = ruleReasons(cs, plan);
""", "batchAudit 复用规则")

s = rep(s, """    @Transactional(readOnly = true)
    public PageResult<Dtos.GraduationRow> page(int page, int size, String result, String keyword) {""",
"""    /* ==================== 手动审核单个学生 ==================== */

    /** 与批量预审完全相同的四条规则，供批量预审与手动审核共用 */
    private List<String> ruleReasons(Dtos.CreditSummary cs, TrainingPlan plan) {
        List<String> reasons = new ArrayList<>();
        if (cs.earnedCredit() < cs.requiredCredit()) {
            reasons.add("总学分不足（" + cs.earnedCredit() + "/" + cs.requiredCredit() + "）");
        }
        if (cs.earnedRequired() < cs.requiredRequired()) {
            reasons.add("必修学分不足（" + cs.earnedRequired() + "/" + cs.requiredRequired() + "）");
        }
        double needElective = plan.getElectiveCredit().doubleValue();
        double gotElective = Math.max(0, cs.earnedCredit() - cs.earnedRequired());
        if (gotElective < needElective) {
            reasons.add("选修学分不足（" + CreditService.round2(gotElective) + "/" + needElective + "）");
        }
        if (cs.gpa() < plan.getMinGpa().doubleValue()) {
            reasons.add("平均绩点不足（" + cs.gpa() + "/" + plan.getMinGpa() + "）");
        }
        return reasons;
    }

    /** 按学号取学生并校验院系数据范围 */
    private Student requireStudent(String studentNo) {
        if (!StringUtils.hasText(studentNo)) {
            throw new BusinessException("请输入学号");
        }
        Student s = studentRepository.findByStudentNo(studentNo.trim())
                .orElseThrow(() -> new BusinessException(404, "学生不存在：" + studentNo));
        Long scoped = scopeHelper.deptId();
        if (scoped != null && (s.getClassInfo() == null || s.getClassInfo().getMajor() == null
                || s.getClassInfo().getMajor().getDept() == null
                || !scoped.equals(s.getClassInfo().getMajor().getDept().getId()))) {
            throw new BusinessException(403, "只能审核本院学生");
        }
        return s;
    }

    /** 该学生专业年级的培养方案 */
    private TrainingPlan requirePlan(Student s) {
        Long majorId = s.getClassInfo() == null || s.getClassInfo().getMajor() == null
                ? null : s.getClassInfo().getMajor().getId();
        return planRepository.findByMajor_IdAndGrade(majorId, s.getEnrollYear())
                .orElseThrow(() -> new BusinessException(409,
                        "该学生所在专业年级（" + s.getEnrollYear() + " 级）还没有配置培养方案，无法审核"));
    }

    /** 手动审核：查询某学生的学分/绩点并给出系统判定，供教务确认 */
    @Transactional(readOnly = true)
    public Dtos.GraduationCheckPreview preview(String studentNo) {
        Student s = requireStudent(studentNo);
        TrainingPlan plan = requirePlan(s);
        Dtos.CreditSummary cs = creditService.summary(s.getId());
        List<String> reasons = ruleReasons(cs, plan);
        String auto = reasons.isEmpty() ? "PASS" : "FAIL";
        String autoReason = reasons.isEmpty() ? null : truncate(String.join("；", reasons), 250);
        List<GraduationAudit> hist = auditRepository.findByStudent_IdOrderByAuditTimeDesc(s.getId());
        GraduationAudit latest = hist.isEmpty() ? null : hist.get(0);
        double needElective = plan.getElectiveCredit().doubleValue();
        double gotElective = Math.max(0, cs.earnedCredit() - cs.earnedRequired());
        return new Dtos.GraduationCheckPreview(s.getId(), s.getStudentNo(), s.getName(),
                s.getClassInfo() == null || s.getClassInfo().getMajor() == null ? null
                        : s.getClassInfo().getMajor().getMajorName(),
                s.getEnrollYear(), plan.getPlanName(),
                cs.requiredCredit(), cs.earnedCredit(),
                cs.requiredRequired(), cs.earnedRequired(),
                needElective, CreditService.round2(gotElective),
                cs.gpa(), plan.getMinGpa().doubleValue(),
                auto, autoReason,
                latest == null ? null : latest.getResult(),
                latest == null || latest.getAuditTime() == null ? null : TIME_FMT.format(latest.getAuditTime()),
                s.getArchived() == null ? 0 : s.getArchived());
    }

    /** 手动审核：写入一条 MANUAL 结论覆盖该学生旧快照，并通知学生 */
    @Transactional
    public Dtos.GraduationRow manualAudit(Dtos.GraduationManualRequest req) {
        if (req == null) {
            throw new BusinessException("请填写审核信息");
        }
        Student s = requireStudent(req.studentNo());
        TrainingPlan plan = requirePlan(s);
        String result = req.result() == null ? "" : req.result().toUpperCase();
        if (!"PASS".equals(result) && !"FAIL".equals(result)) {
            throw new BusinessException("审核结论只能是「通过」或「未通过」");
        }
        Dtos.CreditSummary cs = creditService.summary(s.getId());
        List<String> reasons = ruleReasons(cs, plan);
        String auto = reasons.isEmpty() ? "PASS" : "FAIL";
        String autoReason = reasons.isEmpty() ? null : truncate(String.join("；", reasons), 250);
        String note = req.reason() == null ? "" : req.reason().trim();
        if (!result.equals(auto) && !StringUtils.hasText(note)) {
            throw new BusinessException(409, "审核结论与系统判定（" + ("PASS".equals(auto) ? "通过" : "未通过")
                    + "）不一致，请填写人工审核说明");
        }
        if (note.length() > 240) {
            note = note.substring(0, 240);
        }
        // 与批量预审一致：一个学生只保留一条最新结论
        auditRepository.deleteByStudentIds(List.of(s.getId()));

        GraduationAudit a = new GraduationAudit();
        a.setStudent(s);
        a.setPlan(plan);
        a.setResult(result);
        // 通过时清空未通过原因；不通过时保留规则原因（规则全达标则用说明）
        a.setFailReason("PASS".equals(result) ? null
                : (StringUtils.hasText(autoReason) ? autoReason : (StringUtils.hasText(note) ? note : "人工审核未通过")));
        a.setTotalCredit(BigDecimal.valueOf(cs.earnedCredit()).setScale(1, RoundingMode.HALF_UP));
        a.setGpa(BigDecimal.valueOf(cs.gpa()).setScale(2, RoundingMode.HALF_UP));
        a.setAuditMode("MANUAL");
        a.setAuditor(currentUser.get().getRealName());
        a.setAuditNote(StringUtils.hasText(note) ? note : null);
        auditRepository.save(a);

        // 通知学生本人（点通知可进入「我的毕业预审」）
        if (s.getUserId() != null) {
            StringBuilder content = new StringBuilder();
            content.append("审核人：").append(currentUser.get().getRealName()).append("。");
            if (StringUtils.hasText(note)) {
                content.append("说明：").append(note).append("。");
            }
            if ("FAIL".equals(result) && StringUtils.hasText(autoReason)) {
                content.append("未达标项：").append(autoReason);
            }
            if ("PASS".equals(result)) {
                content.append("已达毕业要求。");
            }
            notificationService.notifyUser(s.getUserId(), "GRADUATION",
                    "毕业审核结果：" + ("PASS".equals(result) ? "通过" : "未通过"),
                    content.toString(), "GRADUATION", a.getId());
        }
        return toRow(a);
    }

    @Transactional(readOnly = true)
    public PageResult<Dtos.GraduationRow> page(int page, int size, String result, String keyword) {""", "手动审核方法")

s = rep(s, """                a.getTotalCredit() == null ? null : a.getTotalCredit().doubleValue(),
                a.getGpa() == null ? null : a.getGpa().doubleValue(),
                a.getAuditTime() == null ? null : TIME_FMT.format(a.getAuditTime()));""",
"""                a.getTotalCredit() == null ? null : a.getTotalCredit().doubleValue(),
                a.getGpa() == null ? null : a.getGpa().doubleValue(),
                a.getAuditTime() == null ? null : TIME_FMT.format(a.getAuditTime()),
                a.getAuditMode(), a.getAuditor(), a.getAuditNote());""", "toRow 扩展")
wr(p, s)

# ---------- Controller ----------
p = BASE + r"\web\GraduationController.java"
s = rd(p)
s = rep(s, """    @GetMapping("/my")
    @PreAuthorize("hasAuthority('student:self')")""",
"""    /** 手动审核：按学号核对某学生是否达到毕业要求（返回系统自动判定与明细） */
    @GetMapping("/preview/{studentNo}")
    @PreAuthorize("hasAuthority('graduation:audit')")
    @Operation(summary = "手动审核：查询某学生是否达到毕业要求", description = "返回学分/绩点与四条规则的自动判定")
    public ApiResponse<Dtos.GraduationCheckPreview> preview(@PathVariable String studentNo) {
        return ApiResponse.ok(graduationService.preview(studentNo));
    }

    /** 手动审核毕业资格：结论与系统判定不一致时必须填写说明；结果通知学生 */
    @PostMapping("/manual-audit")
    @PreAuthorize("hasAuthority('graduation:audit')")
    @Operation(summary = "手动毕业审核", description = "院系教务/管理员按学号审核单个学生；覆盖该学生旧预审快照并通知学生")
    public ApiResponse<Dtos.GraduationRow> manualAudit(@RequestBody Dtos.GraduationManualRequest req) {
        return ApiResponse.ok("审核完成", graduationService.manualAudit(req));
    }

    @GetMapping("/my")
    @PreAuthorize("hasAuthority('student:self')")""", "Controller 手动审核")
wr(p, s)

# ---------- 操作日志名称 ----------
p = BASE + r"\common\OpLogAspect.java"
s = rd(p)
s = rep(s, """            Map.entry("TeacherController.delete", "删除教师"),""",
"""            Map.entry("TeacherController.delete", "删除教师"),
            Map.entry("GraduationController.manualAudit", "毕业资格手动审核"),""", "OpLog 手动审核")
wr(p, s)

# ==================== 前端 ====================
p = FRONT + r"\api\index.js"
s = rd(p)
s = rep(s, """  batch: (majorId, grade) => http.post(`/graduation/audit/batch?majorId=${majorId}&grade=${grade}`),""",
"""  batch: (majorId, grade) => http.post(`/graduation/audit/batch?majorId=${majorId}&grade=${grade}`),
  preview: (studentNo) => http.get(`/graduation/preview/${encodeURIComponent(studentNo)}`),
  manualAudit: (body) => http.post('/graduation/manual-audit', body),""", "api 手动审核")
wr(p, s)

p = FRONT + r"\views\GraduationView.vue"
s = rd(p)
s = rep(s, """      <el-button type="warning" :loading="running" @click="batch">批量预审</el-button>""",
"""      <el-button type="warning" :loading="running" @click="batch">批量预审</el-button>
      <el-button type="primary" @click="openManual">审核</el-button>""", "GraduationView 审核按钮")

s = rep(s, """        <el-table-column prop="auditTime" label="审核时间" width="160" />
      </el-table>""",
"""        <el-table-column label="方式" width="120">
          <template #default="{ row }">
            <el-tag :type="row.auditMode === 'MANUAL' ? 'warning' : 'info'" effect="plain" size="small">
              {{ row.auditMode === 'MANUAL' ? '人工审核' : '自动预审' }}
            </el-tag>
            <div v-if="row.auditor" class="tiny">{{ row.auditor }}</div>
          </template>
        </el-table-column>
        <el-table-column label="人工说明" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="tiny">{{ dash(row.auditNote) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="auditTime" label="审核时间" width="160" />
      </el-table>""", "GraduationView 表格列")

s = rep(s, """    <el-dialog v-model="appealVisible" title="处理预审申诉" width="560px">""",
"""    <el-dialog v-model="manualVisible" title="手动审核毕业资格" width="680px">
      <div style="display: flex; gap: 10px">
        <el-input v-model="manual.studentNo" placeholder="输入学号后点查询（如 2023010101）" @keyup.enter="doPreview" />
        <el-button type="primary" :loading="previewing" @click="doPreview">查询</el-button>
      </div>
      <template v-if="preview">
        <el-descriptions :column="2" border size="small" style="margin-top: 14px">
          <el-descriptions-item label="学生">{{ preview.studentName }}（{{ preview.studentNo }}）</el-descriptions-item>
          <el-descriptions-item label="专业年级">{{ preview.majorName }} · {{ preview.grade }} 级</el-descriptions-item>
          <el-descriptions-item label="培养方案">{{ preview.planName }}</el-descriptions-item>
          <el-descriptions-item label="学籍归档">{{ preview.archived === 1 ? '已归档（只读）' : '未归档' }}</el-descriptions-item>
          <el-descriptions-item label="总学分">{{ preview.earnedCredit }} / 要求 {{ preview.requiredCredit }}</el-descriptions-item>
          <el-descriptions-item label="必修学分">{{ preview.earnedRequired }} / 要求 {{ preview.requiredRequired }}</el-descriptions-item>
          <el-descriptions-item label="选修学分">{{ preview.electiveEarned }} / 要求 {{ preview.electiveRequired }}</el-descriptions-item>
          <el-descriptions-item label="平均绩点">{{ preview.gpa }} / 最低 {{ preview.minGpa }}</el-descriptions-item>
          <el-descriptions-item label="系统判定" :span="2">
            <el-tag :type="preview.autoResult === 'PASS' ? 'success' : 'danger'" effect="light" round>
              {{ preview.autoResult === 'PASS' ? '达标（通过）' : '未达标（未通过）' }}
            </el-tag>
            <span v-if="preview.autoReason" class="tiny" style="margin-left: 8px">{{ preview.autoReason }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="上次审核" :span="2">
            <template v-if="preview.latestResult">
              {{ preview.latestResult === 'PASS' ? '通过' : '未通过' }} · {{ preview.latestAuditTime }}
            </template>
            <span v-else class="tiny">尚未审核过</span>
          </el-descriptions-item>
        </el-descriptions>
        <el-form style="margin-top: 14px" label-width="90px">
          <el-form-item label="审核结论">
            <el-radio-group v-model="manual.result">
              <el-radio-button label="PASS">通过</el-radio-button>
              <el-radio-button label="FAIL">未通过</el-radio-button>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="审核说明">
            <el-input v-model="manual.reason" type="textarea" :rows="2"
                      :placeholder="manual.result !== preview.autoResult ? '与系统判定不一致，必须填写人工审核说明' : '可留空；审核说明与结论会一起通知学生'" />
          </el-form-item>
        </el-form>
      </template>
      <template #footer>
        <el-button @click="manualVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" :disabled="!preview" @click="confirmManual">提交审核</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="appealVisible" title="处理预审申诉" width="560px">""", "GraduationView 手动审核弹窗")

s = rep(s, """const saving = ref(false)

async function loadAppeals() {""",
"""const saving = ref(false)
const manualVisible = ref(false)
const previewing = ref(false)
const preview = ref(null)
const manual = reactive({ studentNo: '', result: 'PASS', reason: '' })

function openManual() {
  preview.value = null
  manual.studentNo = ''
  manual.result = 'PASS'
  manual.reason = ''
  manualVisible.value = true
}

async function doPreview() {
  if (!manual.studentNo.trim()) return ElMessage.warning('请输入学号')
  previewing.value = true
  try {
    preview.value = await graduationApi.preview(manual.studentNo.trim())
    manual.result = preview.value.autoResult
    manual.reason = ''
  } finally {
    previewing.value = false
  }
}

async function confirmManual() {
  if (!preview.value) return
  if (manual.result !== preview.value.autoResult && !manual.reason.trim()) {
    return ElMessage.warning('审核结论与系统判定不一致，请填写人工审核说明')
  }
  saving.value = true
  try {
    await graduationApi.manualAudit({ studentNo: preview.value.studentNo, result: manual.result, reason: manual.reason })
    ElMessage.success('审核完成，结果已通知学生')
    manualVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function loadAppeals() {""", "GraduationView 手动审核脚本")
wr(p, s)

p = FRONT + r"\views\NoticesView.vue"
s = rd(p)
s = rep(s, """  GRAD_APPEAL: '毕业申诉',
  GRAD_APPEAL_RESULT: '申诉结果'
}""",
"""  GRAD_APPEAL: '毕业申诉',
  GRAD_APPEAL_RESULT: '申诉结果',
  GRADUATION: '毕业审核'
}""", "NoticesView 类型")
s = rep(s, """  GRAD_APPEAL: 'warning',
  GRAD_APPEAL_RESULT: 'success'
}""",
"""  GRAD_APPEAL: 'warning',
  GRAD_APPEAL_RESULT: 'success',
  GRADUATION: 'primary'
}""", "NoticesView 标签")
wr(p, s)

io.open(r"D:\JavaClass\Final_Project\tools\_patch_grad_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
