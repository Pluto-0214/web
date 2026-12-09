<template>
  <div class="login-screen">
    <!-- 左侧：只保留装饰图案与品牌标识，文案已去掉 -->
    <div class="login-art">
      <div class="blob blob-main"></div>
      <div class="blob blob-sub"></div>
      <div class="cloud c1"></div>
      <div class="cloud c2"></div>
      <div class="cloud c3"></div>
      <span class="sparkle" style="left: 16%; top: 18%"></span>
      <span class="sparkle blue" style="left: 38%; top: 64%; width: 10px; height: 10px"></span>
      <span class="sparkle orange" style="right: 22%; top: 26%"></span>

      <div class="brand">
        <div class="brand-mark">橙</div>
        <div class="brand-text">
          <strong>云橙教务</strong>
          <span>CloudOrange Affairs</span>
        </div>
      </div>
    </div>

    <!-- 右侧：登录卡（无副标题、无快捷登录） -->
    <div class="login-side">
      <div class="login-card">
        <h2>欢迎回来</h2>

        <el-form :model="form" label-position="top" @submit.prevent="onSubmit">
          <el-form-item label="账号 / 学号">
            <el-input v-model="form.username" placeholder="请输入账号" size="large" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input v-model="form.password" type="password" placeholder="请输入密码" size="large" show-password />
          </el-form-item>
          <el-button type="primary" size="large" :loading="loading" @click="onSubmit">进入系统</el-button>
        </el-form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../stores/user'

const router = useRouter()
const route = useRoute()
const store = useUserStore()

const form = reactive({ username: '', password: '' })
const loading = ref(false)

async function onSubmit() {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入账号和密码')
    return
  }
  loading.value = true
  try {
    await store.login(form.username.trim(), form.password)
    ElMessage.success('登录成功')
    const redirect = route.query.redirect || '/dashboard'
    router.replace(redirect)
  } finally {
    loading.value = false
  }
}
</script>
