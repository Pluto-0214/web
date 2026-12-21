<template>
  <div class="login-screen">
    <!-- 左侧：插画区（纯 CSS 形状 + 品牌 + 文案） -->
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

      <div class="login-copy">
        <h1>让每一份学籍档案<br />都有清晰的<em>来路与去处</em></h1>
        <p>
          从入学建档、学籍异动审批，到学分进度与毕业资格审核——<br />
          把原来散落在表格和纸质材料里的流程，收进一条可追溯的线上链路。
        </p>
        <div class="feature-pills">
          <span class="sticker"><i class="dot"></i>学籍全生命周期</span>
          <span class="sticker"><i class="dot"></i>异动审批状态机</span>
          <span class="sticker"><i class="dot"></i>毕业资格预审</span>
        </div>
        <p class="script" style="margin-top: 30px">— To the End of Lands · Route 03 —</p>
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
          <div style="display: flex; justify-content: flex-end; margin: -6px 0 12px">
            <router-link to="/forgot-password" style="font-size: 12.5px; color: #2b6be8; text-decoration: none">忘记密码？</router-link>
          </div>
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
import { homePath } from '../router'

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
    // 学生没有驾驶舱权限，登录后进「我的学籍」；其余角色进驾驶舱
    const redirect = route.query.redirect || homePath(store)
    router.replace(redirect)
  } finally {
    loading.value = false
  }
}
</script>
