<template>
  <div>
    <div class="card panel" style="max-width: 720px">
      <div style="display: flex; align-items: center; margin-bottom: 12px">
        <h3 style="margin: 0">规则阈值</h3>
        <span class="tiny" style="margin-left: auto">保存后重新生成预警即按新阈值计算</span>
      </div>
      <el-form v-loading="loading" label-width="220px">
        <el-form-item v-for="s in items" :key="s.key" :label="s.description || s.key">
          <el-input v-model="s.value" style="width: 160px" />
          <span class="tiny" style="margin-left: 10px">{{ s.key }}</span>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="save">保存</el-button>
          <el-button @click="load">重置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="card panel" style="max-width: 900px; margin-top: 14px">
      <div style="display: flex; align-items: center; margin-bottom: 12px">
        <h3 style="margin: 0">异动审批环节</h3>
        <span class="tiny" style="margin-left: auto">可改环节名称与参与角色；停用「辅导员审核」则学生提交后直接进入教务处终审（终审环节不可停用）</span>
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
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { approvalApi, settingApi } from '../api'

const items = ref([])
const stages = ref([])
const stageSaving = ref(false)
const loading = ref(false)
const saving = ref(false)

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
    items.value = await settingApi.all()
  } finally {
    loading.value = false
  }
}

async function save() {
  saving.value = true
  try {
    const map = {}
    for (const s of items.value) map[s.key] = s.value
    await settingApi.update(map)
    ElMessage.success('配置已保存')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  load()
  loadStages()
})
</script>
