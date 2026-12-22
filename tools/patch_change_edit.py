# -*- coding: utf-8 -*-
"""学生异动申请：草稿可修改（类型/原因），审核中（待辅导员/待院系教务）可撤回为草稿并清空中间审核结果。"""
import io

BASE = r"D:\JavaClass\Final_Project\src\main\java\com\yunorange\edu"
FRONT = r"D:\JavaClass\Final_Project\frontend\src"
LOG = []


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def rep(s, old, new, tag):
    if old not in s:
        LOG.append("!! 未匹配: " + tag)
        return s
    LOG.append("ok: " + tag)
    return s.replace(old, new, 1)


# ---------- Service ----------
p = BASE + r"\service\StatusChangeService.java"
s = rd(p)
s = rep(s, """    /** 学生撤回：待辅导员审核 → 回到草稿；管理员/教务也可处理 */
    @Transactional
    public Dtos.StatusChangeRow withdraw(Long id) {
        StudentStatusChange c = get(id);
        checkOwn(c);
        if (!"PENDING_TEACHER".equals(c.getStatus())) {
            throw new BusinessException(409, "只有「待辅导员审核」的申请可以撤回，当前状态：" + statusText(c.getStatus()));
        }
        c.setStatus("DRAFT");
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);
        return toRow(c);
    }""",
"""    /**
     * 学生修改草稿：只允许改自己的、且处于草稿状态的申请（异动类型 / 申请原因）。
     * 审核中的申请需要先撤回为草稿再修改。
     */
    @Transactional
    public Dtos.StatusChangeRow update(Long id, Dtos.StatusChangeApply req) {
        StudentStatusChange c = get(id);
        checkOwn(c);
        if (!"DRAFT".equals(c.getStatus())) {
            throw new BusinessException(409, "只有草稿状态的申请可以修改；审核中的申请请先撤回，当前状态："
                    + statusText(c.getStatus()));
        }
        if (req == null || !TYPES.contains(req.changeType())) {
            throw new BusinessException("不支持的异动类型：" + (req == null ? null : req.changeType()));
        }
        if (!StringUtils.hasText(req.reason()) || req.reason().trim().length() < 6) {
            throw new BusinessException("申请原因至少 6 个字，便于老师审核");
        }
        c.setChangeType(req.changeType());
        c.setReason(req.reason().trim());
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);
        return toRow(c);
    }

    /** 学生撤回：审核中（待辅导员审核 / 待院系教务终审）→ 回到草稿；管理员/教务也可处理 */
    @Transactional
    public Dtos.StatusChangeRow withdraw(Long id) {
        StudentStatusChange c = get(id);
        checkOwn(c);
        if (!"PENDING_TEACHER".equals(c.getStatus()) && !"PENDING_AFFAIRS".equals(c.getStatus())) {
            throw new BusinessException(409, "只有审核中的申请（待辅导员审核 / 待院系教务终审）可以撤回，当前状态："
                    + statusText(c.getStatus()));
        }
        c.setStatus("DRAFT");
        // 撤回后重新提交要从头走审批：清空已产生的中间审核结论
        c.setTeacherAuditor(null);
        c.setTeacherOpinion(null);
        c.setTeacherAuditTime(null);
        c.setAuditBy(null);
        c.setAuditOpinion(null);
        c.setAuditTime(null);
        c.setVersion(c.getVersion() + 1);
        changeRepository.save(c);
        return toRow(c);
    }""", "withdraw/update")
wr(p, s)

# ---------- Controller ----------
p = BASE + r"\web\StatusChangeController.java"
s = rd(p)
s = rep(s, """    @PostMapping("/{id}/withdraw")""",
"""    @PutMapping("/{id}")
    @PreAuthorize("hasAnyAuthority('change:apply','change:view')")
    @Operation(summary = "修改异动草稿", description = "只能改自己的草稿（类型 / 申请原因）；审核中的申请需先撤回")
    public ApiResponse<Dtos.StatusChangeRow> update(@PathVariable Long id, @RequestBody Dtos.StatusChangeApply req) {
        return ApiResponse.ok("已保存修改", statusChangeService.update(id, req));
    }

    @PostMapping("/{id}/withdraw")""", "Controller update")
wr(p, s)

# ---------- OpLog ----------
p = BASE + r"\common\OpLogAspect.java"
s = rd(p)
s = rep(s, """            Map.entry("TeacherController.assignClasses", "指定辅导员管理班级"),""",
"""            Map.entry("TeacherController.assignClasses", "指定辅导员管理班级"),
            Map.entry("StatusChangeController.update", "修改异动申请"),""", "OpLog 修改异动")
wr(p, s)

# ---------- api ----------
p = FRONT + r"\api\index.js"
s = rd(p)
s = rep(s, """  apply: (body) => http.post('/status-changes', body),""",
"""  apply: (body) => http.post('/status-changes', body),
  update: (id, body) => http.put(`/status-changes/${id}`, body),""", "api change update")
wr(p, s)

# ---------- MyChangesView ----------
p = FRONT + r"\views\MyChangesView.vue"
s = rd(p)
s = rep(s, """      <span class="tiny">流程：提交 → 辅导员审核 → 院系教务终审 → 归档</span>""",
"""      <span class="tiny">流程：提交 → 辅导员审核 → 院系教务终审 → 归档；草稿可修改，审核中可撤回后修改</span>""", "MyChanges 提示")
s = rep(s, """        <el-table-column label="操作" width="230" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openView(row)">查看</el-button>
            <el-button v-if="row.status === 'DRAFT'" link @click="submit(row)">提交</el-button>
            <el-button v-if="row.status === 'DRAFT'" link type="danger" @click="remove(row)">删除</el-button>
            <el-button v-if="row.status === 'PENDING_TEACHER'" link type="warning" @click="withdraw(row)">撤回</el-button>
          </template>
        </el-table-column>""",
"""        <el-table-column label="操作" width="320" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openView(row)">查看</el-button>
            <el-button v-if="['DRAFT', 'PENDING_TEACHER', 'PENDING_AFFAIRS'].includes(row.status)" link @click="startEdit(row)">修改</el-button>
            <el-button v-if="row.status === 'DRAFT'" link @click="submit(row)">提交</el-button>
            <el-button v-if="row.status === 'DRAFT'" link type="danger" @click="remove(row)">删除</el-button>
            <el-button v-if="['PENDING_TEACHER', 'PENDING_AFFAIRS'].includes(row.status)" link type="warning" @click="withdraw(row)">撤回</el-button>
          </template>
        </el-table-column>""", "MyChanges 操作列")
s = rep(s, """    <el-dialog v-model="applyVisible" title="新建异动申请" width="560px">""",
"""    <el-dialog v-model="applyVisible" :title="editingId ? '修改异动申请' : '新建异动申请'" width="560px">""", "MyChanges 弹窗标题")
s = rep(s, """        <el-button type="primary" :loading="saving" @click="saveApply">保存草稿</el-button>""",
"""        <el-button type="primary" :loading="saving" @click="saveApply">{{ editingId ? '保存修改' : '保存草稿' }}</el-button>""", "MyChanges 保存按钮")
s = rep(s, """const applyForm = reactive({ changeType: '休学', reason: '' })""",
"""const applyForm = reactive({ changeType: '休学', reason: '' })
const editingId = ref(null)""", "MyChanges editingId")
s = rep(s, """function openApply() {
  Object.assign(applyForm, { changeType: changeTypes.value[0] || '休学', reason: '' })
  applyVisible.value = true
}

async function saveApply() {
  if ((applyForm.reason || '').trim().length < 6) return ElMessage.warning('申请原因至少 6 个字')
  saving.value = true
  try {
    await changeApi.apply(applyForm)
    ElMessage.success('已保存为草稿，记得点「提交」进入审批')
    applyVisible.value = false
    search()
  } finally {
    saving.value = false
  }
}""",
"""function openApply() {
  editingId.value = null
  Object.assign(applyForm, { changeType: changeTypes.value[0] || '休学', reason: '' })
  applyVisible.value = true
}

/** 修改申请：草稿直接改；审核中的先撤回为草稿再改（撤回会清空已有的审核结论） */
async function startEdit(row) {
  if (row.status !== 'DRAFT') {
    await ElMessageBox.confirm(
      `该申请当前为「${statusText(row.status)}」，修改需要先撤回为草稿、重新提交后重新走审批，是否继续？`,
      '修改申请',
      { type: 'warning' }
    )
    await changeApi.withdraw(row.id)
    ElMessage.success('已撤回为草稿，可以修改了')
  }
  editingId.value = row.id
  applyForm.changeType = row.changeType
  applyForm.reason = row.reason || ''
  applyVisible.value = true
}

async function saveApply() {
  if ((applyForm.reason || '').trim().length < 6) return ElMessage.warning('申请原因至少 6 个字')
  saving.value = true
  try {
    if (editingId.value) {
      await changeApi.update(editingId.value, { changeType: applyForm.changeType, reason: applyForm.reason })
      ElMessage.success('修改已保存')
    } else {
      await changeApi.apply(applyForm)
      ElMessage.success('已保存为草稿，记得点「提交」进入审批')
    }
    applyVisible.value = false
    editingId.value = null
    search()
  } finally {
    saving.value = false
  }
}""", "MyChanges 编辑逻辑")
s = rep(s, """async function withdraw(row) {
  await ElMessageBox.confirm('撤回后申请回到草稿，可修改后重新提交，确定吗？', '撤回申请', { type: 'warning' })""",
"""async function withdraw(row) {
  await ElMessageBox.confirm('撤回后申请回到草稿，已产生的审核结论会清空，可修改后重新提交，确定吗？', '撤回申请', { type: 'warning' })""", "MyChanges 撤回文案")
wr(p, s)

io.open(r"D:\JavaClass\Final_Project\tools\_patch_changeedit_log.txt", "w", encoding="utf-8").write("\n".join(LOG))
print("\n".join(LOG))
