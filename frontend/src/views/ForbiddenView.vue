<template>
  <div class="card panel" style="text-align: center; padding: 56px 24px">
    <div style="font-size: 40px; margin-bottom: 10px">🚫</div>
    <h2 style="margin: 0 0 8px">当前角色没有这个模块的权限</h2>
    <p class="tiny" style="max-width: 520px; margin: 0 auto 18px">
      前端路由守卫已拦截；即使手动调用接口，后端 `@PreAuthorize` 也会返回 403 —— 这正是「防越权」的演示点。
    </p>
    <el-button type="primary" @click="$router.replace('/dashboard')">回到驾驶舱</el-button>
  </div>
</template>

<script setup></script>
