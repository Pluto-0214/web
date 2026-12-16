# -*- coding: utf-8 -*-
"""毕业审核页：把「审核」按钮移到每一行；「结论」改为「状态」（待审核/通过/未通过）。
- 批量预审改为「生成待审核快照」：不覆盖已人工审核的记录，也不删除旧记录（保护申诉引用）
- 状态口径：人工审核为准；系统预审记录显示「待审核」
- 页面筛选按 状态（待审核/通过/未通过）+ 学号姓名，导出同步
"""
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


# ---------- Dtos ----------
p = BASE + r"\dto\Dtos.java"
s = rd(p)
s = rep(s, """    public record BatchResult(String planName, int total, int pass, int fail) {
    }""",
"""    public record BatchResult(String planName, int total, int pass, int fail, int skipped) {
    }""", "BatchResult skipped")
wr(p, s)

# ---------- GraduationService ----------
p = BASE + r"\service\GraduationService.java"
s = rd(p)
s = rep(s, """        // 先清掉旧快照，避免重复预审导致结果重复堆积
        auditRepository.deleteByStudentIds(students.stream().map(Student::getId).toList());

        int pass = 0, fail = 0;
        for (Student s : students) {
            Dtos.CreditSummary cs = creditService.summary(s.getId());
            List<String> reasons = ruleReasons(cs, plan);

            GraduationAudit a = new GraduationAudit();
            a.setStudent(s);
            a.setPlan(plan);
            a.setResult(reasons.isEmpty() ? "PASS" : "FAIL");
            a.setFailReason(reasons.isEmpty() ? null : truncate(String.join("；", reasons), 250));
            a.setTotalCredit(BigDecimal.valueOf(cs.earnedCredit()).setScale(1, RoundingMode.HALF_UP));
            a.setGpa(BigDecimal.valueOf(cs.gpa()).setScale(2, RoundingMode.HALF_UP));
            auditRepository.save(a);

            if (reasons.isEmpty()) {
                pass++;
            } else {
                fail++;
            }
        }
        return new Dtos.BatchResult(plan.getPlanName(), students.size(), pass, fail);
    }""",
"""        // 批量预审只生成/刷新「系统预审」快照：
        // ① 已人工审核的学生保持不变（不会被批量预审覆盖）；
        // ② 就地更新原记录而不是删除重建，避免申诉引用的旧预审记录被删导致外键冲突。
        int pass = 0, fail = 0, skipped = 0;
        for (Student s : students) {
            List<GraduationAudit> hist = auditRepository.findByStudent_IdOrderByAuditTimeDesc(s.getId());
            GraduationAudit existing = hist.isEmpty() ? null : hist.get(0);
            if (existing != null && "MANUAL".equals(existing.getAuditMode())) {
                skipped++;
                if ("PASS".equals(existing.getResult())) {
                    pass++;
                } else {
                    fail++;
                }
                continue;
            }
            Dtos.CreditSummary cs = creditService.summary(s.getId());
            List<String> reasons = ruleReasons(cs, plan);

            GraduationAudit a = existing == null ? new GraduationAudit() : existing;
            if (existing == null) {
                a.setStudent(s);
            }
            a.setPlan(plan);
            a.setResult(reasons.isEmpty() ? "PASS" : "FAIL");
            a.setFailReason(reasons.isEmpty() ? null : truncate(String.join("；", reasons), 250));
            a.setTotalCredit(BigDecimal.valueOf(cs.earnedCredit()).setScale(1, RoundingMode.HALF_UP));
            a.setGpa(BigDecimal.valueOf(cs.gpa()).setScale(2, RoundingMode.HALF_UP));
            a.setAuditMode("AUTO");
            a.setAuditor(null);
            a.setAuditNote(null);
            a.setAuditTime(java.time.LocalDateTime.now());
            auditRepository.save(a);

            if (reasons.isEmpty()) {
                pass++;
            } else {
                fail++;
            }
        }
        return new Dtos.BatchResult(plan.getPlanName(), students.size(), pass, fail, skipped);
    }""", "batchAudit 不覆盖人工审核")

s = rep(s, """    @Transactional(readOnly = true)
    public PageResult<Dtos.GraduationRow> page(int page, int size, String result, String keyword) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        Page<GraduationAudit> data = auditRepository.findAll(buildSpec(result, keyword),""",
"""    @Transactional(readOnly = true)
    public PageResult<Dtos.GraduationRow> page(int page, int size, String status, String keyword) {
        int safePage = Math.max(page, 1);
        int safeSize = Math.min(Math.max(size, 1), 100);

        Page<GraduationAudit> data = auditRepository.findAll(buildSpec(status, keyword),""", "page 参数 status")

s = rep(s, """    /** 导出用：当前筛选条件下的全部预审结果，不分页 */
    @Transactional(readOnly = true)
    public List<Dtos.GraduationRow> listAll(String result, String keyword) {
        return auditRepository.findAll(buildSpec(result, keyword),""",
"""    /** 导出用：当前筛选条件下的全部预审结果，不分页 */
    @Transactional(readOnly = true)
    public List<Dtos.GraduationRow> listAll(String status, String keyword) {
        return auditRepository.findAll(buildSpec(status, keyword),""", "listAll 参数 status")

s = rep(s, """    private Specification<GraduationAudit> buildSpec(String result, String keyword) {
        return (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            Long scopedDept = scopeHelper.deptId();
            if (scopedDept != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), scopedDept));
            }
            if (StringUtils.hasText(result)) {
                ps.add(cb.equal(root.get("result"), result));
            }""",
"""    private Specification<GraduationAudit> buildSpec(String status, String keyword) {
        return (root, query, cb) -> {
            List<Predicate> ps = new ArrayList<>();
            Long scopedDept = scopeHelper.deptId();
            if (scopedDept != null) {
                ps.add(cb.equal(root.get("student").get("classInfo").get("major").get("dept").get("id"), scopedDept));
            }
            // 状态口径：人工审核过才算「通过 / 未通过」，否则显示「待审核」
            if ("PENDING".equals(status)) {
                ps.add(cb.notEqual(root.get("auditMode"), "MANUAL"));
            } else if (StringUtils.hasText(status)) {
                ps.add(cb.equal(root.get("auditMode"), "MANUAL"));
                ps.add(cb.equal(root.get("result"), status));
            }""", "buildSpec 状态过滤")
wr(p, s)

# ---------- GraduationController ----------
p = BASE + r"\web\GraduationController.java"
s = rd(p)
s = rep(s, """            @RequestParam(required = false) String result,
            @RequestParam(required = false) String keyword) {
        return ApiResponse.ok(graduationService.page(page, size, result, keyword));""",
"""            @RequestParam(required = false) String status,
            @RequestParam(required = false) String keyword) {
        return ApiResponse.ok(graduationService.page(page, size, status, keyword));""", "Controller page status")
wr(p, s)

# ---------- ExportController ----------
p = BASE + r"\web\ExportController.java"
s = rd(p)
s = rep(s, """    @Operation(summary = "导出毕业审核结果", description = "按结论与关键字筛选")
    public ResponseEntity<byte[]> exportGraduation(
            @RequestParam(required = false) String result,
            @RequestParam(required = false) String keyword) throws IOException {
        List<Dtos.GraduationRow> rows = graduationService.listAll(result, keyword);""",
"""    @Operation(summary = "导出毕业审核结果", description = "按状态（待审核/通过/未通过）与关键字筛选")
    public ResponseEntity<byte[]> exportGraduation(
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String keyword) throws IOException {
        List<Dtos.GraduationRow> rows = graduationService.listAll(status, keyword);""", "Export status")
wr(p, s)

# ---------- ExcelExportService ----------
p = BASE + r"\service\ExcelExportService.java"
s = rd(p)
s = rep(s, """        String[] headers = {"学号", "姓名", "专业", "年级", "结论", "已修学分", "GPA", "未通过原因", "审核时间"};
        List<String[]> data = rows.stream().map(g -> new String[]{
                g.studentNo(), g.studentName(), g.majorName(),
                g.grade() == null ? "" : g.grade() + "级",
                "PASS".equals(g.result()) ? "通过" : "未通过",
                g.totalCredit() == null ? "" : String.valueOf(g.totalCredit()),
                g.gpa() == null ? "" : String.valueOf(g.gpa()),
                nullSafe(g.failReason()), nullSafe(g.auditTime())
        }).toList();""",
"""        String[] headers = {"学号", "姓名", "专业", "年级", "状态", "审核方式", "审核人", "已修学分", "GPA", "未通过原因/说明", "审核时间"};
        List<String[]> data = rows.stream().map(g -> new String[]{
                g.studentNo(), g.studentName(), g.majorName(),
                g.grade() == null ? "" : g.grade() + "级",
                "MANUAL".equals(g.auditMode())
                        ? ("PASS".equals(g.result()) ? "通过" : "未通过") : "待审核",
                "MANUAL".equals(g.auditMode()) ? "人工审核" : "系统预审",
                nullSafe(g.auditor()),
                g.totalCredit() == null ? "" : String.valueOf(g.totalCredit()),
                g.gpa() == null ? "" : String.valueOf(g.gpa()),
                nullSafe(g.failReason()), nullSafe(g.auditTime())
        }).toList();""", "Excel 状态列")
wr(p, s)

# ==================== 前端 ====================
p = FRONT + r"\views\GraduationView.vue"
s = rd(p)

# 工具栏：去掉审核按钮；加关键字；筛选改为状态
s = rep(s, """      <el-button type="warning" :loading="running" @click="batch">批量预审</el-button>
      <el-button type="primary" @click="openManual">审核</el-button>
      <el-button :loading="exporting" @click="exportExcel">导出 Excel</el-button>
      <div style="flex: 1"></div>
      <el-select v-model="result" placeholder="全部结论" clearable style="width: 130px" @change="search">
        <el-option label="通过" value="PASS" />
        <el-option label="未通过" value="FAIL" />
      </el-select>""",
"""      <el-button type="warning" :loading="running" @click="batch">批量预审</el-button>
      <el-button :loading="exporting" @click="exportExcel">导出 Excel</el-button>
      <div style="flex: 1"></div>
      <el-input v-model="keyword" placeholder="学号 / 姓名" clearable style="width: 150px" @keyup.enter="search" @clear="search" />
      <el-select v-model="status" placeholder="全部状态" clearable style="width: 130px" @change="search">
        <el-option label="待审核" value="PENDING" />
        <el-option label="通过" value="PASS" />
        <el-option label="未通过" value="FAIL" />
      </el-select>
      <el-button type="primary" @click="search">查询</el-button>""", "工具栏")

s = rep(s, """        ① 已修总学分 ≥ 方案总学分　② 必修学分达标　③ 选修学分达标　④ 平均绩点 ≥ 方案最低绩点（默认 2.00）。四条全部满足才判「通过」。""",
"""        ① 已修总学分 ≥ 方案总学分　② 必修学分达标　③ 选修学分达标　④ 平均绩点 ≥ 方案最低绩点（默认 2.00）。
        「批量预审」只生成系统预审快照，此时状态为「待审核」；教务点击每条记录右侧的「审核」确认后，状态才变为「通过」或「未通过」。""", "判定规则说明")

s = rep(s, """        <el-table-column label="结论" width="100">
          <template #default="{ row }">
            <el-tag :type="row.result === 'PASS' ? 'success' : 'danger'" effect="light" round>
              {{ row.result === 'PASS' ? '通过' : '未通过' }}
            </el-tag>
          </template>
        </el-table-column>""",
"""        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.auditMode === 'MANUAL' ? (row.result === 'PASS' ? 'success' : 'danger') : 'warning'" effect="light" round>
              {{ row.auditMode === 'MANUAL' ? (row.result === 'PASS' ? '通过' : '未通过') : '待审核' }}
            </el-tag>
          </template>
        </el-table-column>""", "状态列")

s = rep(s, """        <el-table-column label="未通过原因" min-width="260">""",
"""        <el-table-column label="未通过原因/说明" min-width="260">""", "原因列名")

s = rep(s, """            <el-tag :type="row.auditMode === 'MANUAL' ? 'warning' : 'info'" effect="plain" size="small">
              {{ row.auditMode === 'MANUAL' ? '人工审核' : '自动预审' }}
            </el-tag>""",
"""            <el-tag :type="row.auditMode === 'MANUAL' ? 'warning' : 'info'" effect="plain" size="small">
              {{ row.auditMode === 'MANUAL' ? '人工审核' : '系统预审' }}
            </el-tag>""", "方式标签")

s = rep(s, """        <el-table-column prop="auditTime" label="审核时间" width="160" />
      </el-table>""",
"""        <el-table-column prop="auditTime" label="审核时间" width="160" />
        <el-table-column label="操作" width="90" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openAudit(row)">审核</el-button>
          </template>
        </el-table-column>
      </el-table>""", "操作列")

s = rep(s, """    <el-dialog v-model="manualVisible" title="手动审核毕业资格" width="680px">""",
"""    <el-dialog v-model="manualVisible" title="审核毕业资格" width="680px">""", "弹窗标题")

# 脚本：筛选变量、openAudit、load、export、batch 消息
s = rep(s, """const result = ref(null)""", """const status = ref(null)
const keyword = ref('')""", "状态筛选变量")

s = rep(s, """function openManual() {
  preview.value = null
  manual.studentNo = ''
  manual.result = 'PASS'
  manual.reason = ''
  manualVisible.value = true
}""",
"""/** 右侧栏「审核」：直接带入该学生学号并加载核对信息 */
async function openAudit(row) {
  preview.value = null
  manual.studentNo = row.studentNo
  manual.result = 'PASS'
  manual.reason = ''
  manualVisible.value = true
  await doPreview()
}""", "openAudit")

s = rep(s, """    const res = await graduationApi.page({ page: page.current, size: page.size, result: result.value || undefined })""",
"""    const res = await graduationApi.page({
      page: page.current,
      size: page.size,
      status: status.value || undefined,
      keyword: keyword.value || undefined
    })""", "load 参数")

s = rep(s, """    const r = await graduationApi.batch(form.majorId, form.grade)
    ElMessage.success(`预审完成：共 ${r.total} 人，通过 ${r.pass}，未通过 ${r.fail}`)""",
"""    const r = await graduationApi.batch(form.majorId, form.grade)
    ElMessage.success(`预审完成：共 ${r.total} 人，通过 ${r.pass}，未通过 ${r.fail}`
      + (r.skipped ? `（其中 ${r.skipped} 人已人工审核，结果保持不变）` : ''))""", "batch 消息")

s = rep(s, """    const res = await exportApi.graduation({ result: result.value || undefined })""",
"""    const res = await exportApi.graduation({ status: status.value || undefined, keyword: keyword.value || undefined })""", "导出参数")
wr(p, s)

io.open(r"D:\JavaClass\Final_Project\tools\_patch_gradstatus_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
