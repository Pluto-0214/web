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
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { settingApi } from '../api'

const items = ref([])
const loading = ref(false)
const saving = ref(false)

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

onMounted(load)
</script>
