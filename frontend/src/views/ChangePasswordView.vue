<template>
  <div class="login-screen center">
    <div class="login-card" style="max-width: 460px">
      <div class="brand-row">
        <div class="brand-mark">橙</div>
        <div class="brand-text">
          <strong>完成注册</strong>
          <span>First Login · Set Password</span>
        </div>
      </div>

      <p class="tiny" style="margin-bottom: 14px">
        初次登录需要设置你自己的密码，设置完成后即可正常使用系统。当前账号：<b>{{ store.user?.username }}</b>
      </p>

      <el-form :model="form" label-position="top" @submit.prevent="onSubmit">
        <el-form-item label="原密码（初始密码 123456）">
          <el-input v-model="form.oldPassword" type="password" size="large" show-password placeholder="请输入原密码" />
        </el-form-item>
        <el-form-item label="新密码（至少 8 位，含字母和数字）">
          <el-input v-model="form.newPassword" type="password" size="large" show-password placeholder="设置新密码" />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="form.confirm" type="password" size="large" show-password placeholder="再输入一次" />
        </el-form-item>
        <el-button type="primary" size="large" :loading="loading" @click="onSubmit">保存并进入系统</el-button>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { authApi } from '../api'
import { useUserStore } from '../stores/user'
import { homePath } from '../router'

const router = useRouter()
const store = useUserStore()
const loading = ref(false)
const form = reactive({ oldPassword: '', newPassword: '', confirm: '' })

async function onSubmit() {
  if (!form.oldPassword || !form.newPassword) return ElMessage.warning('请填写原密码与新密码')
  if (form.newPassword.length < 8) return ElMessage.warning('新密码至少 8 位')
  if (!/[A-Za-z]/.test(form.newPassword) || !/[0-9]/.test(form.newPassword)) {
    return ElMessage.warning('新密码必须同时包含字母和数字')
  }
  if (form.newPassword !== form.confirm) return ElMessage.warning('两次输入的新密码不一致')
  loading.value = true
  try {
    const data = await authApi.changePassword({ oldPassword: form.oldPassword, newPassword: form.newPassword })
    // 改密后后端已签发新令牌，直接替换登录态，不需要再登录一次
    store.applyLogin(data)
    ElMessage.success('登录成功')
    router.replace(homePath(store))
  } finally {
    loading.value = false
  }
}
</script>
