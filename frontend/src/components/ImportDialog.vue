<template>
  <el-dialog
    :model-value="modelValue"
    :title="title"
    width="620px"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div class="tiny" style="margin-bottom: 10px">
      先下载模板、按列填写后再上传；<b>第 1 行是表头不要删</b>。每一行独立校验，失败的行不影响其他行，导入结束会给出失败原因。
    </div>

    <div style="display: flex; gap: 10px; align-items: center; margin-bottom: 12px">
      <el-button @click="downloadTemplate">下载模板</el-button>
      <input ref="fileInput" type="file" accept=".xlsx" @change="onPick" />
    </div>

    <div v-if="result" style="margin-top: 12px">
      <el-alert
        :type="result.failed > 0 ? 'warning' : 'success'"
        :closable="false"
        :title="`共 ${result.total} 行，成功 ${result.success} 行，失败 ${result.failed} 行`"
      />
      <ul v-if="result.errors && result.errors.length" class="err-list">
        <li v-for="(e, i) in result.errors" :key="i">{{ e }}</li>
      </ul>
    </div>

    <template #footer>
      <el-button @click="$emit('update:modelValue', false)">关闭</el-button>
      <el-button type="primary" :loading="loading" :disabled="!file" @click="doImport">开始导入</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { importApi } from '../api'
import { saveBlobResponse } from '../utils/download'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  type: { type: String, required: true }
})
const emit = defineEmits(['update:modelValue', 'done'])

const file = ref(null)
const loading = ref(false)
const result = ref(null)
const fileInput = ref(null)

const titles = { students: '批量导入学生', teachers: '批量导入教师', scores: '批量导入成绩', users: '批量导入用户账号' }
const title = computed(() => titles[props.type] || '批量导入')

function onPick(e) {
  file.value = e.target.files[0] || null
  result.value = null
}

async function downloadTemplate() {
  const res = await importApi.template(props.type)
  saveBlobResponse(res, `${props.type}-template.xlsx`)
}

async function doImport() {
  if (!file.value) return
  loading.value = true
  result.value = null
  try {
    const data = await importApi[props.type](file.value)
    result.value = data
    ElMessage.success(`导入完成：成功 ${data.success} 行，失败 ${data.failed} 行`)
    if (data.success > 0) emit('done')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.err-list {
  margin-top: 8px;
  max-height: 180px;
  overflow: auto;
  color: #b45309;
  font-size: 13px;
  padding-left: 18px;
}
</style>
