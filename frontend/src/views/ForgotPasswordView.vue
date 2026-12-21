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

      <p class="tiny" style="margin-bottom: 14px; line-height: 1.8">
        输入账号与新密码，并填写右侧图形验证码（不区分大小写，点击图片可刷新）。
        新密码至少 8 位且同时包含字母和数字，不能是初始密码 123456。
      </p>

      <el-form :model="form" label-position="top" @submit.prevent>
        <el-form-item label="账号 / 学号 / 工号">
          <el-input v-model="form.username" size="large" placeholder="请输入登录账号" />
        </el-form-item>
        <el-form-item label="新密码（至少 8 位，含字母和数字）">
          <el-input v-model="form.newPassword" type="password" size="large" show-password placeholder="设置新密码" />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="form.confirm" type="password" size="large" show-password placeholder="再输入一次新密码" />
        </el-form-item>
        <el-form-item label="图形验证码">
          <div style="display: flex; gap: 10px; align-items: center">
            <el-input v-model="form.captchaCode" size="large" maxlength="4" placeholder="请输入图形验证码（不区分大小写）" style="flex: 1" />
            <div style="flex: none; display: flex; flex-direction: column; align-items: center; gap: 4px">
              <img
                v-if="captchaImage"
                :src="captchaImage"
                alt="图形验证码"
                title="点击刷新验证码"
                @click="refreshCaptcha"
                style="width: 120px; height: 42px; border-radius: 8px; border: 1px solid #dbe7fb; cursor: pointer; display: block"
              />
              <a href="javascript:void(0)" style="font-size: 12px; color: #2b6be8; text-decoration: none" @click="refreshCaptcha">换一张</a>
            </div>
          </div>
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
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { authApi } from '../api'

const router = useRouter()
const form = reactive({ username: '', newPassword: '', confirm: '', captchaCode: '' })
const captchaId = ref('')
const captchaImage = ref('')
const loading = ref(false)

async function refreshCaptcha() {
  try {
    const res = await authApi.captcha()
    captchaId.value = res.captchaId
    captchaImage.value = res.imageBase64
    form.captchaCode = ''
  } catch (e) {
    /* 错误提示由请求拦截器统一处理 */
  }
}

async function reset() {
  if (!form.username.trim()) return ElMessage.warning('请输入账号')
  if (form.newPassword.length < 8) return ElMessage.warning('新密码至少 8 位')
  if (!/[A-Za-z]/.test(form.newPassword) || !/[0-9]/.test(form.newPassword)) {
    return ElMessage.warning('新密码必须同时包含字母和数字')
  }
  if (form.newPassword !== form.confirm) return ElMessage.warning('两次输入的新密码不一致')
  if (form.newPassword === '123456') return ElMessage.warning('新密码不能使用初始密码 123456')
  if (!/^[A-Za-z0-9]{4}$/.test(form.captchaCode.trim())) return ElMessage.warning('请输入 4 位图形验证码')
  if (!captchaId.value) {
    await refreshCaptcha()
    return ElMessage.warning('图形验证码已过期，已刷新，请重新输入')
  }
  loading.value = true
  try {
    await authApi.forgotReset({
      username: form.username.trim(),
      captchaId: captchaId.value,
      captchaCode: form.captchaCode.trim(),
      newPassword: form.newPassword
    })
    ElMessage.success('密码已重置，请使用新密码登录')
    router.replace({ name: 'login' })
  } catch (e) {
    // 验证码错误 / 过期 / 已使用：自动换一张，避免用户重复提交旧验证码
    await refreshCaptcha()
  } finally {
    loading.value = false
  }
}

onMounted(refreshCaptcha)
</script>
