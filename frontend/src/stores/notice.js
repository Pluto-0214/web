import { defineStore } from 'pinia'
import { noticeApi } from '../api'

/**
 * 通知未读数：左侧导航徽标、顶部未读提示条、通知中心三处共用同一份数据。
 * 通知中心里点开一条或“全部标记已读”后调用 setUnread，徽标会立即同步减少。
 */
export const useNoticeStore = defineStore('notice', {
  state: () => ({ unread: 0 }),
  actions: {
    setUnread(n) {
      this.unread = Math.max(0, Number(n) || 0)
    },
    /** 向服务端取一次最新未读数；失败时不影响主流程 */
    async refresh() {
      try {
        const res = await noticeApi.my({ page: 1, size: 1 })
        this.unread = res.unread || 0
      } catch (e) {
        /* 通知拉取失败不影响主流程 */
      }
      return this.unread
    }
  }
})
