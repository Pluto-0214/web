<template>
  <div>
    <div class="card panel" style="margin-bottom: 14px">
      <span class="tiny">勾选即授权；保存后接口立即按新权限拦截，对应角色刷新页面或重新登录后菜单随之变化。系统管理员必须保留「角色权限」权限。</span>
    </div>
    <div v-for="r in roles" :key="r.roleCode" class="card panel" style="margin-bottom: 14px">
      <div style="display: flex; align-items: center; margin-bottom: 10px">
        <h3 style="margin: 0">{{ r.roleName }}（{{ r.roleCode }}）</h3>
        <span class="tiny" style="margin-left: 12px">{{ r.description }}</span>
        <el-button type="primary" size="small" style="margin-left: auto" :loading="savingCode === r.roleCode" @click="save(r)">
          保存
        </el-button>
      </div>
      <el-checkbox-group v-model="checked[r.roleCode]">
        <el-checkbox v-for="p in permissions" :key="p.code" :label="p.code" style="margin-right: 14px">
          {{ p.name }}<span class="tiny">（{{ p.module }}）</span>
        </el-checkbox>
      </el-checkbox-group>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { roleApi } from '../api'

const roles = ref([])
const permissions = ref([])
const checked = reactive({})
const savingCode = ref('')

async function load() {
  const [list, perms] = await Promise.all([roleApi.roles(), roleApi.permissions()])
  roles.value = list
  permissions.value = perms
  for (const r of list) checked[r.roleCode] = [...(r.permissions || [])]
}

async function save(role) {
  savingCode.value = role.roleCode
  try {
    await roleApi.save(role.roleCode, checked[role.roleCode] || [])
    ElMessage.success(`${role.roleName} 的权限已保存`)
  } finally {
    savingCode.value = ''
  }
}

onMounted(load)
</script>
