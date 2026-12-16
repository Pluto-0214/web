<template>
  <router-view />
</template>

<script setup>
import { onMounted } from 'vue'
import { useUserStore } from './stores/user'

const store = useUserStore()

// 每次刷新页面重新拉取用户与权限：管理员在「角色权限」里改完权限后，
// 对应角色刷新页面即可看到新的菜单与按钮，不需要重新登录。
onMounted(async () => {
  if (!store.token) return
  try {
    await store.fetchMe()
  } catch (e) {
    store.logout()
  }
})
</script>
