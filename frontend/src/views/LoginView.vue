<template>
  <div class="login-screen">
    <!-- 左侧插画区：纯 CSS 形状，无图片资源 -->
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

    <!-- 右侧登录卡 -->
    <div class="login-side">
      <div class="login-card">
        <span class="sparkle orange" style="right: 24px; top: 24px"></span>
        <h2>欢迎回来</h2>
        <p class="sub">请使用教务分配的账号登录（演示账号见下方）</p>

        <el-form :model="form" label-position="top" @submit.prevent="onSubmit">
          <el-form-item label="账号 / 学号">
            <el-input v-model="form.username" placeholder="例如 admin 或 affairs" size="large" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input v-model="form.password" type="password" placeholder="请输入密码" size="large" show-password />
          </el-form-item>
          <el-button type="primary" size="large" :loading="loading" @click="onSubmit">进入系统</el-button>
        </el-form>

        <div class="demo-box">
          <div class="title">一键填入演示角色</div>
          <div class="demo-chips">
            <button v-for="d in demos" :key="d.u" class="chip" type="button" @click="fill(d.u)">
              {{ d.label }}
            </button>
          </div>
        </div>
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

const form = reactive({ username: 'admin', password: '123456' })
const loading = ref(false)
const demos = [
  { u: 'admin', label: '系统管理员' },
  { u: 'affairs', label: '教务管理员' },
  { u: 'teacher', label: '教师' },
  { u: '2023010101', label: '学生' }
]

function fill(u) {
  form.username = u
  form.password = '123456'
}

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
