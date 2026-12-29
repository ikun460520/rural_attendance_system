<template>
  <el-container class="app-shell">
    <el-aside width="232px" class="aside">
      <div class="sidebar-brand">
        <span class="emblem">益</span>
        <div class="brand-text">
          <strong>公益岗位管理</strong>
          <small>青石镇 · 考勤与补贴</small>
        </div>
      </div>

      <div class="menu-caption">功能导航</div>

      <el-menu
        :default-active="activeMenu"
        router
        class="menu"
      >
        <el-menu-item index="/dashboard">
          <el-icon><HomeFilled /></el-icon><span>工作台</span>
        </el-menu-item>
        <el-menu-item index="/attendance">
          <el-icon><Clock /></el-icon><span>考勤打卡</span>
        </el-menu-item>
        <el-menu-item index="/leave">
          <el-icon><Calendar /></el-icon><span>请假管理</span>
        </el-menu-item>
        <el-menu-item index="/subsidy">
          <el-icon><Wallet /></el-icon><span>补贴管理</span>
        </el-menu-item>
        <el-menu-item v-if="store.canManage" index="/positions">
          <el-icon><Briefcase /></el-icon><span>岗位管理</span>
        </el-menu-item>
        <el-menu-item index="/workers">
          <el-icon><UserFilled /></el-icon><span>人员档案</span>
        </el-menu-item>
        <el-menu-item index="/reports">
          <el-icon><TrendCharts /></el-icon><span>统计报表</span>
        </el-menu-item>
        <el-menu-item index="/notices">
          <el-icon><Bell /></el-icon><span>通知公告</span>
        </el-menu-item>
        <el-menu-item index="/profile">
          <el-icon><Setting /></el-icon><span>个人中心</span>
        </el-menu-item>
      </el-menu>

      <div class="aside-foot">
        <div class="aside-foot-card">
          <span class="dot"></span>
          <div>
            <strong>阳光公益 · 情暖乡村</strong>
            <small>规范考勤 · 精准补贴</small>
          </div>
        </div>
      </div>
    </el-aside>

    <el-container class="body">
      <el-header class="header">
        <div class="crumb">
          <span class="crumb-root">工作台</span>
          <span class="crumb-sep">/</span>
          <span class="current">{{ route.meta.title || '工作台' }}</span>
        </div>
        <div class="header-right">
          <span class="today">{{ todayText }}</span>
          <span class="divider"></span>
          <div class="user-chip">
            <span class="avatar">{{ avatarChar }}</span>
            <span class="who">
              <strong>{{ store.realName }}</strong>
              <small>{{ store.roleLabel }}</small>
            </span>
          </div>
          <el-button text class="logout" @click="logout">
            <el-icon><SwitchButton /></el-icon>退出
          </el-button>
        </div>
      </el-header>

      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useUserStore } from '../stores/user'

const route = useRoute()
const router = useRouter()
const store = useUserStore()

const activeMenu = computed(() => route.path)

const avatarChar = computed(() => {
  const name = (store.realName || store.user?.username || '用').trim()
  return name.slice(0, 1)
})

const todayText = computed(() => {
  const now = new Date()
  const weeks = ['日', '一', '二', '三', '四', '五', '六']
  return `${now.getMonth() + 1} 月 ${now.getDate()} 日 · 星期${weeks[now.getDay()]}`
})

async function logout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      confirmButtonText: '退出',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return
  }
  store.logout()
  router.push('/login')
}
</script>

<style scoped>
.app-shell {
  height: 100vh;
  background:
    radial-gradient(900px 420px at 100% -10%, rgba(246, 207, 134, 0.2), transparent 62%),
    radial-gradient(820px 480px at -10% 110%, rgba(22, 120, 90, 0.12), transparent 62%),
    var(--bg);
}

/* ---------------- 侧边栏 ---------------- */
.aside {
  position: relative;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: linear-gradient(178deg, #0b3b31 0%, #0f4c3d 48%, #135a45 100%);
  box-shadow: 6px 0 24px -12px rgba(7, 40, 33, 0.55);
}

.aside::before {
  content: "";
  position: absolute;
  right: -150px;
  top: -130px;
  width: 340px;
  height: 340px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(246, 207, 134, 0.2), rgba(246, 207, 134, 0) 70%);
  pointer-events: none;
}

.aside::after {
  content: "";
  position: absolute;
  left: -130px;
  bottom: -150px;
  width: 300px;
  height: 300px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.07);
  box-shadow: 0 0 0 44px rgba(255, 255, 255, 0.022), 0 0 0 88px rgba(255, 255, 255, 0.016);
  pointer-events: none;
}

.sidebar-brand {
  position: relative;
  z-index: 1;
  height: 86px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 20px;
  color: #fff;
}

.sidebar-brand .emblem {
  flex: none;
  width: 42px;
  height: 42px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: linear-gradient(140deg, #f9dfa4 0%, #e2a544 55%, #c8851c 100%);
  color: #0e4f40;
  font-family: var(--font-serif);
  font-size: 22px;
  font-weight: 700;
  box-shadow: 0 0 0 4px rgba(246, 207, 134, 0.14), 0 10px 20px -8px rgba(0, 0, 0, 0.5);
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.35;
}

.brand-text strong {
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 1.5px;
}

.brand-text small {
  margin-top: 3px;
  font-size: 11px;
  letter-spacing: 1px;
  color: rgba(255, 255, 255, 0.56);
}

.menu-caption {
  position: relative;
  z-index: 1;
  padding: 10px 26px 8px;
  font-size: 11px;
  letter-spacing: 3px;
  color: rgba(255, 255, 255, 0.38);
}

.menu {
  position: relative;
  z-index: 1;
  flex: 1;
  min-height: 0;
  border-right: none;
  padding-top: 2px;
  overflow-y: auto;
  --el-menu-bg-color: transparent;
  --el-menu-text-color: rgba(255, 255, 255, 0.76);
  --el-menu-active-color: #ffe3a6;
  --el-menu-hover-bg-color: rgba(255, 255, 255, 0.07);
  --el-menu-item-height: 46px;
}

.menu :deep(.el-menu-item) {
  position: relative;
  height: 46px;
  line-height: 46px;
  margin: 3px 12px;
  padding-left: 16px !important;
  border-radius: 12px;
  font-size: 14px;
  letter-spacing: 0.6px;
  transition: background 0.22s ease, color 0.22s ease;
}

.menu :deep(.el-menu-item .el-icon) {
  font-size: 17px;
  margin-right: 10px;
}

.menu :deep(.el-menu-item::before) {
  content: "";
  position: absolute;
  left: 0;
  top: 13px;
  bottom: 13px;
  width: 3px;
  border-radius: 2px;
  background: linear-gradient(180deg, #f9dfa4, #e2a544);
  opacity: 0;
  transition: opacity 0.2s ease;
}

.menu :deep(.el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.07);
  color: #fff;
}

.menu :deep(.el-menu-item.is-active) {
  background: linear-gradient(90deg, rgba(246, 207, 134, 0.24) 0%, rgba(246, 207, 134, 0.07) 100%);
  color: #ffe3a6;
  font-weight: 600;
}

.menu :deep(.el-menu-item.is-active::before) {
  opacity: 1;
}

.aside-foot {
  position: relative;
  z-index: 1;
  padding: 14px 16px 18px;
}

.aside-foot-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.09);
}

.aside-foot-card .dot {
  flex: none;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #f6cf86;
  box-shadow: 0 0 0 4px rgba(246, 207, 134, 0.16);
}

.aside-foot-card strong {
  display: block;
  font-size: 12.5px;
  font-weight: 600;
  letter-spacing: 1px;
  color: rgba(255, 255, 255, 0.88);
}

.aside-foot-card small {
  display: block;
  margin-top: 3px;
  font-size: 11px;
  letter-spacing: 0.6px;
  color: rgba(255, 255, 255, 0.46);
}

/* ---------------- 顶栏 ---------------- */
.body {
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

.header {
  position: relative;
  z-index: 2;
  height: 68px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 28px;
  background: rgba(255, 255, 255, 0.76);
  border-bottom: 1px solid rgba(232, 229, 217, 0.85);
  backdrop-filter: blur(14px) saturate(1.2);
}

.crumb {
  display: flex;
  align-items: center;
  gap: 10px;
}

.crumb-root {
  font-size: 13px;
  letter-spacing: 1px;
  color: var(--ink-3);
}

.crumb-sep {
  color: #cdc8b6;
  font-size: 13px;
}

.crumb .current {
  position: relative;
  padding-left: 12px;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 1.2px;
  color: var(--ink);
}

.crumb .current::before {
  content: "";
  position: absolute;
  left: 0;
  top: 50%;
  width: 5px;
  height: 5px;
  margin-top: -2.5px;
  border-radius: 50%;
  background: var(--gold);
  box-shadow: 0 0 0 3px rgba(217, 151, 43, 0.16);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 14px;
}

.today {
  font-size: 12.5px;
  letter-spacing: 0.6px;
  color: var(--ink-3);
}

.divider {
  width: 1px;
  height: 22px;
  background: var(--line);
}

.user-chip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 14px 4px 4px;
  border-radius: 999px;
  background: #f8f5ec;
  border: 1px solid #ede8d8;
  transition: box-shadow 0.2s ease;
}

.user-chip:hover {
  box-shadow: 0 6px 16px -8px rgba(21, 46, 40, 0.25);
}

.user-chip .avatar {
  flex: none;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: linear-gradient(140deg, #249a72 0%, #0e5a45 100%);
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  box-shadow: 0 4px 10px -4px rgba(14, 90, 69, 0.55);
}

.user-chip .who {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}

.user-chip .who strong {
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.4px;
  color: var(--ink);
}

.user-chip .who small {
  font-size: 11px;
  letter-spacing: 0.5px;
  color: var(--ink-3);
}

.logout {
  color: var(--ink-2);
  font-size: 13px;
  letter-spacing: 0.5px;
}

.logout .el-icon {
  margin-right: 4px;
}

.logout:hover {
  color: var(--danger);
  background: rgba(192, 69, 58, 0.06);
}

/* ---------------- 主区域 ---------------- */
.main {
  min-height: 0;
  padding: 24px 28px 36px;
  overflow-y: auto;
  background: transparent;
}
</style>
