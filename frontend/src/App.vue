<template>
  <router-view />
</template>

<script setup>
// 根组件只负责渲染当前路由；布局由 MainLayout 承担。
// 登录态校正放在路由守卫里（见 router/index.js），避免首屏与守卫竞争。
</script>
