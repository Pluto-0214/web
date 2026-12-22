<template>
  <div>
    <div class="card panel" style="max-width: 900px">
      <div style="display: flex; align-items: flex-start; margin-bottom: 14px">
        <div>
          <h3 style="margin: 0">规则阈值</h3>
          <div class="tiny" style="margin-top: 4px">设定学业预警的判定标准；保存后需在「学业预警」页重新生成预警，才会按新阈值重算</div>
        </div>
        <el-tag type="info" effect="plain" round style="margin-left: auto; flex: none">学业预警</el-tag>
      </div>

      <el-row v-loading="loading" :gutter="14">
        <el-col v-for="s in sortedItems" :key="s.key" :xs="24" :sm="12">
          <div class="rule-card">
            <div class="rule-head">
              <div class="rule-title">{{ meta(s.key).title }}</div>
              <el-tag size="small" effect="plain" round>{{ meta(s.key).tag }}</el-tag>
            </div>
            <p class="rule-desc">{{ meta(s.key).hint }}</p>
            <div class="rule-input">
              <el-input-number
                :model-value="numOf(s.key)"
                :min="1"
                :max="meta(s.key).max"
                :step="1"
                :precision="0"
                controls-position="right"
                style="width: 150px"
                @change="(v) => setNum(s.key, v)"
              />
              <span class="rule-unit">{{ meta(s.key).unit }}</span>
              <span class="tiny rule-key">{{ s.key }}</span>
            </div>
          </div>
        </el-col>
      </el-row>

      <div class="rule-tip">
        <span style="font-weight: 600; color: var(--ink)">当前规则：</span>
        同一学期挂科 ≥ <b>{{ numOf('warning.fail-count') }}</b> 门触发成绩预警；已修学分落后 ≥
        <b>{{ numOf('warning.credit-gap') }}</b> 学分触发学分预警。判断只用「已发布」成绩、同一门课多轮取最高分；
        重新生成会清掉该学期旧的预警与处理记录，并重新通知学生和辅导员。
      </div>

      <div class="rule-foot">
        <el-button link type="primary" @click="router.push({ name: 'warnings' })">前往「学业预警」</el-button>
        <div style="flex: 1"></div>
        <el-button :disabled="!dirty" @click="reset">重置</el-button>
        <el-button type="primary" :loading="saving" :disabled="!dirty" @click="save">保存</el-button>
      </div>
    </div>

    <div class="card panel" style="max-width: 900px; margin-top: 14px">
      <div style="display: flex; align-items: center; margin-bottom: 12px">
        <h3 style="margin: 0">异动审批环节</h3>
        <span class="tiny" style="margin-left: auto">可改环节名称与参与角色；停用「辅导员审核」则学生提交后直接进入院系教务终审（终审环节不可停用）</span>
      </div>
      <el-table :data="stages" size="small">
        <el-table-column prop="seq" label="顺序" width="70" />
        <el-table-column label="环节名称" width="220">
          <template #default="{ row }">
            <el-input v-model="row.stageName" size="small" />
          </template>
        </el-table-column>
        <el-table-column label="参与角色（逗号分隔）" min-width="220">
          <template #default="{ row }">
            <el-input v-model="row.roleCodes" size="small" placeholder="如 COUNSELOR 或 ADMIN,AFFAIRS" />
          </template>
        </el-table-column>
        <el-table-column label="启用" width="90">
          <template #default="{ row }">
            <el-switch v-model="row.enabled" :active-value="1" :inactive-value="0" :disabled="row.stageCode === 'AFFAIRS'" />
          </template>
        </el-table-column>
      </el-table>
      <div style="margin-top: 12px">
        <el-button type="primary" :loading="stageSaving" @click="saveStages">保存审批环节</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { approvalApi, settingApi } from '../api'

const router = useRouter()
const items = ref([])
const origin = reactive({})
const stages = ref([])
const stageSaving = ref(false)
const loading = ref(false)
const saving = ref(false)

/** 两个预警阈值的展示文案（key 与数据库 system_config 一致） */
const RULES = {
  'warning.fail-count': {
    title: '成绩预警阈值',
    tag: '成绩预警',
    unit: '门',
    max: 10,
    hint: '同一学期不及格课程门数达到该值即触发成绩预警；只统计已发布成绩，同一门课多轮取最高分。'
  },
  'warning.credit-gap': {
    title: '学分预警阈值',
    tag: '学分预警',
    unit: '学分',
    max: 60,
    hint: '已修学分比培养方案要求落后达到该值即触发学分预警；已修学分只统计已发布且及格的培养方案内课程。'
  }
}
const ORDER = ['warning.fail-count', 'warning.credit-gap']

const sortedItems = computed(() =>
  [...items.value].sort((a, b) => ORDER.indexOf(a.key) - ORDER.indexOf(b.key))
)

function meta(key) {
  return RULES[key] || { title: key, tag: key, unit: '', max: 999, hint: '' }
}

function numOf(key) {
  const s = items.value.find((x) => x.key === key)
  const n = Number(s?.value)
  return Number.isFinite(n) ? n : 0
}

function setNum(key, v) {
  const s = items.value.find((x) => x.key === key)
  if (!s) return
  s.value = v === null || v === undefined || Number.isNaN(v) ? '' : String(v)
}

const dirty = computed(() => items.value.some((s) => String(s.value) !== String(origin[s.key] ?? '')))

async function loadStages() {
  stages.value = await approvalApi.stages()
}

async function saveStages() {
  stageSaving.value = true
  try {
    await approvalApi.save(stages.value.map((s) => ({ ...s })))
    ElMessage.success('审批环节已保存')
  } finally {
    stageSaving.value = false
  }
}

async function load() {
  loading.value = true
  try {
    const list = await settingApi.all()
    items.value = list
    for (const s of list) origin[s.key] = s.value
  } finally {
    loading.value = false
  }
}

function reset() {
  for (const s of items.value) s.value = origin[s.key] ?? ''
  ElMessage.info('已还原为上次保存的值')
}

async function save() {
  for (const s of items.value) {
    const raw = String(s.value)
    const v = Number(raw)
    if (!/^\d+$/.test(raw) || !Number.isInteger(v)) {
      return ElMessage.warning(`${meta(s.key).title}必须是非负整数`)
    }
    if (v < 1) return ElMessage.warning(`${meta(s.key).title}至少为 1`)
    if (v > meta(s.key).max) return ElMessage.warning(`${meta(s.key).title}不能超过 ${meta(s.key).max}`)
  }
  saving.value = true
  try {
    const map = {}
    for (const s of items.value) map[s.key] = String(s.value)
    await settingApi.update(map)
    for (const s of items.value) origin[s.key] = s.value
    ElMessage.success('配置已保存，到「学业预警」重新生成后按新阈值计算')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  load()
  loadStages()
})
</script>

<style scoped>
.rule-card {
  box-sizing: border-box;
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 16px 16px 14px;
  background: linear-gradient(180deg, #fbfdff, #f4f9ff);
  margin-bottom: 14px;
  height: 100%;
}

.rule-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}

.rule-title {
  font-weight: 600;
  font-size: 14px;
  color: var(--ink);
}

.rule-desc {
  margin: 0 0 12px;
  min-height: 44px;
  font-size: 12.5px;
  line-height: 1.75;
  color: var(--ink-2);
}

.rule-input {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.rule-unit {
  font-size: 12.5px;
  color: var(--ink-2);
}

.rule-key {
  margin-left: auto;
  font-family: ui-monospace, Consolas, monospace;
  opacity: 0.8;
}

.rule-tip {
  padding: 10px 14px;
  border-radius: 12px;
  border: 1px dashed var(--line-strong);
  background: #f4f9ff;
  font-size: 12.5px;
  line-height: 1.85;
  color: var(--ink-2);
}

.rule-tip b {
  color: #1b52c4;
  font-weight: 600;
}

.rule-foot {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 14px;
}
</style>
