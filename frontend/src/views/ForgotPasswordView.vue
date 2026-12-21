<template>
  <div class="login-screen center">
    <div class="login-card" style="max-width: 460px">
      <div class="brand-row">
        <div class="brand-mark">橙</div>
        <div class="brand-text">
          <strong>找回密码</strong>
          <span>Forgot Password</span>
        </div>
      </div>

      <el-alert v-if="issued" type="success" :closable="false" show-icon style="margin-bottom: 14px">
        <template #title>验证码已生成（演示环境直接显示）</template>
        <div style="line-height: 1.9">
          账号 <b>{{ issued.username }}</b> 的验证码：<b style="font-size: 16px; letter-spacing: 2px">{{ issued.demoCode }}</b><br />
          <span v-if="issued.maskedPhone">已“发送”到绑定手机 {{ issued.maskedPhone }}；</span>
          有效期 {{ Math.max(1, Math.round(issued.expiresInSeconds / 60)) }} 分钟。正式环境应通过短信或邮箱发送，本演示环境直接在页面显示。
        </div>
      </el-alert>
      <p class="tiny" style="margin-bottom: 14px; line-height: 1.8">
        输入登录账号获取验证码，再设置新密码；新密码至少 8 位且同时包含字母和数字，不能是初始密码 123456。
        管理员 / 教务处账号没有绑定手机号，演示环境同样展示验证码。
      </p>

      <el-form :model="form" label-position="top" @submit.prevent>
        <el-form-item label="账号 / 学号 / 工号">
          <el-input v-model="form.username" size="large" placeholder="请输入登录账号" @keyup.enter="sendCode" />
        </el-form-item>
        <el-form-item label="验证码（6 位数字）">
          <div style="display: flex; gap: 10px">
            <el-input v-model="form.code" size="large" maxlength="6" placeholder="请输入收到的验证码" />
            <el-button size="large" style="width: 150px; flex: none" :loading="sending" :disabled="countdown > 0" @click="sendCode">
              {{ countdown > 0 ? `${countdown} 秒后重发` : (issued ? '重新获取' : '获取验证码') }}
            </el-button>
          </div>
        </el-form-item>
        <el-form-item label="新密码（至少 8 位，含字母和数字）">
          <el-input v-model="form.newPassword" type="password" size="large" show-password placeholder="设置新密码" />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="form.confirm" type="password" size="large" show-password placeholder="再输入一次新密码" />
        </el-form-item>
        <el-button type="primary" size="large" style="width: 100%" :loading="loading" @click="reset">重置密码</el-button>
        <div style="text-align: center; margin-top: 14px">
          <router-link to="/login" style="font-size: 12.5px; color: #2b6be8; text-decoration: none">返回登录</router-link>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { onUnmounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { authApi } from '../api'

const router = useRouter()
const form = reactive({ username: '', code: '', newPassword: '', confirm: '' })
const sending = ref(false)
const loading = ref(false)
const issued = ref(null)
const countdown = ref(0)
let timer = null

function startCountdown(sec) {
  countdown.value = Math.max(1, Math.min(Number(sec) || 60, 60))
  if (timer) clearInterval(timer)
  timer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) {
      clearInterval(timer)
      timer = null
      countdown.value = 0
    }
  }, 1000)
}

async function sendCode() {
  if (!form.username.trim()) return ElMessage.warning('请先输入账号')
  sending.value = true
  try {
    const res = await authApi.forgotCode(form.username.trim())
    issued.value = res
    form.code = ''
    startCountdown(res.resendAfterSeconds || 60)
    ElMessage.success('验证码已生成，请在 5 分钟内完成重置')
  } finally {
    sending.value = false
  }
}

async function reset() {
  if (!form.username.trim()) return ElMessage.warning('请先输入账号')
  if (!issued.value) return ElMessage.warning('请先点「获取验证码」')
  if (!/^\d{6}$/.test(form.code.trim())) return ElMessage.warning('请输入 6 位数字验证码')
  if (form.newPassword.length < 8) return ElMessage.warning('新密码至少 8 位')
  if (!/[A-Za-z]/.test(form.newPassword) || !/[0-9]/.test(form.newPassword)) {
    return ElMessage.warning('新密码必须同时包含字母和数字')
  }
  if (form.newPassword !== form.confirm) return ElMessage.warning('两次输入的新密码不一致')
  if (form.newPassword === '123456') return ElMessage.warning('新密码不能使用初始密码 123456')
  loading.value = true
  try {
    await authApi.forgotReset({ username: form.username.trim(), code: form.code.trim(), newPassword: form.newPassword })
    ElMessage.success('密码已重置，请使用新密码登录')
    router.replace({ name: 'login' })
  } finally {
    loading.value = false
  }
}

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>
