<template>
  <div class="card panel">
    <div v-if="loading" class="tiny">加载中…</div>
    <student-detail-panel v-else :detail="detail" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { studentApi } from '../api'
import StudentDetailPanel from '../components/StudentDetailPanel.vue'

const detail = ref(null)
const loading = ref(true)

onMounted(async () => {
  try {
    detail.value = await studentApi.mine()
  } finally {
    loading.value = false
  }
})
</script>
