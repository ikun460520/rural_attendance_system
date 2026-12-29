<template>
  <div>
    <div class="hero">
      <div class="hero-text">
        <div class="hero-badge">{{ monthText }} · 工作概览</div>
        <div class="hero-hello">{{ greeting }}，{{ store.realName }}</div>
        <div class="hero-sub">{{ todayText }}　{{ store.canManage ? '以下是本月管理概览' : '以下是您本月的工作概览' }}</div>
      </div>
      <svg class="hero-art" viewBox="0 0 460 180" preserveAspectRatio="xMaxYMax slice" aria-hidden="true">
        <circle cx="356" cy="58" r="30" fill="#f6cf86" opacity="0.95" />
        <circle cx="356" cy="58" r="46" fill="none" stroke="#f6cf86" stroke-opacity="0.28" stroke-width="1.5" />
        <circle cx="356" cy="58" r="62" fill="none" stroke="#f6cf86" stroke-opacity="0.14" stroke-width="1.5" />
        <path d="M0,150 C 70,118 130,132 190,112 S 310,96 380,122 S 430,112 460,120 L460,180 L0,180 Z" fill="#ffffff" opacity="0.08" />
        <path d="M120,180 C 190,140 250,150 320,128 S 420,124 460,140 L460,180 Z" fill="#ffffff" opacity="0.1" />
        <path d="M20,180 C 100,146 180,162 260,150 S 400,150 460,166 L460,180 Z" fill="#f6cf86" opacity="0.12" />
      </svg>
    </div>

    <div class="stat-row">
      <div v-for="card in cards" :key="card.label" class="stat-card dash-stat">
        <span class="stat-icon">
          <el-icon><component :is="iconOf(card.label)" /></el-icon>
        </span>
        <div class="stat-body">
          <div class="label">{{ card.label }}</div>
          <div class="value">
            {{ card.value }}<span v-if="card.unit" class="unit">{{ card.unit }}</span>
          </div>
        </div>
      </div>
    </div>

    <el-row :gutter="18">
      <el-col :span="15">
        <div class="panel">
          <div class="panel-head">
            <h3>岗位在岗人数</h3>
            <span class="muted">共 {{ positions.length }} 个岗位</span>
          </div>
          <el-table :data="positions" size="small" style="width: 100%">
            <el-table-column prop="name" label="岗位" min-width="120" />
            <el-table-column prop="village_name" label="所属村" width="110" />
            <el-table-column prop="category" label="类别" width="80" />
            <el-table-column label="在岗 / 名额" width="110">
              <template #default="{ row }">
                <el-progress
                  :percentage="Math.round((row.occupied / row.quota) * 100)"
                  :stroke-width="8"
                  :show-text="false"
                  color="#16785a"
                />
                <span class="muted" style="font-size: 12px">
                  {{ row.occupied }} / {{ row.quota }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="日补贴" width="90" align="right">
              <template #default="{ row }">
                <span class="rate">{{ row.daily_rate }}</span> 元
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>

      <el-col :span="9">
        <div class="panel">
          <div class="panel-head"><h3>待办事项</h3></div>
          <div v-if="!todos.length" class="empty-tip">暂无待办事项</div>
          <div v-for="item in todos" :key="item.type" class="todo-item">
            <span class="todo-left">
              <span class="todo-dot" :class="item.type"></span>{{ item.title }}
            </span>
            <span class="todo-count">{{ item.count }}</span>
          </div>
        </div>

        <div class="panel">
          <div class="panel-head"><h3>最新公告</h3></div>
          <div v-for="notice in notices" :key="notice.id" class="notice-item">
            <div class="notice-title">
              <el-tag v-if="notice.level === '重要'" size="small" type="danger" effect="plain">重要</el-tag>
              {{ notice.title }}
            </div>
            <div class="muted notice-time">{{ notice.created_at }}</div>
          </div>
          <div v-if="!notices.length" class="empty-tip">暂无公告</div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import http from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const cards = ref([])
const todos = ref([])
const notices = ref([])
const positions = ref([])
const month = ref('')

const ICONS = {
  在岗岗位: 'Briefcase',
  在册人员: 'UserFilled',
  今日出勤: 'CircleCheckFilled',
  待审批补贴: 'Tickets',
  本月已批补贴: 'Coin',
  本月出勤: 'Calendar',
  本月补贴: 'Wallet',
  今日考勤: 'Clock',
}

function iconOf(label) {
  return ICONS[label] || 'DataLine'
}

const now = new Date()
const hour = now.getHours()

const greeting = computed(() => {
  if (hour < 9) return '早上好'
  if (hour < 12) return '上午好'
  if (hour < 14) return '中午好'
  if (hour < 18) return '下午好'
  return '晚上好'
})

const todayText = computed(() => {
  const weeks = ['日', '一', '二', '三', '四', '五', '六']
  return `${now.getFullYear()} 年 ${now.getMonth() + 1} 月 ${now.getDate()} 日 星期${weeks[now.getDay()]}`
})

const monthText = computed(() => {
  if (!month.value) return '本月'
  const [y, m] = month.value.split('-')
  return `${y} 年 ${Number(m)} 月`
})

onMounted(async () => {
  const [summary, todoRes, noticeRes] = await Promise.all([
    http.get('/overview/summary'),
    http.get('/overview/todo'),
    http.get('/notices'),
  ])
  cards.value = summary.data.cards || []
  month.value = summary.data.month || ''
  todos.value = todoRes.data || []
  notices.value = (noticeRes.data || []).slice(0, 4)

  if (store.canManage) {
    const { data } = await http.get('/positions', { params: { status: 'active' } })
    positions.value = data
  }
})
</script>

<style scoped>
/* ---------------- 顶部问候横幅 ---------------- */
.hero {
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 132px;
  margin-bottom: 20px;
  padding: 24px 30px;
  border-radius: 22px;
  color: #fff;
  background: linear-gradient(115deg, #0c4136 0%, #11604a 48%, #1a8061 100%);
  box-shadow: 0 18px 40px -20px rgba(11, 65, 52, 0.65);
}

.hero::before {
  content: "";
  position: absolute;
  right: 18%;
  top: -90px;
  width: 260px;
  height: 260px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(246, 207, 134, 0.22), rgba(246, 207, 134, 0) 70%);
  pointer-events: none;
}

.hero-text {
  position: relative;
  z-index: 1;
}

.hero-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 13px;
  margin-bottom: 12px;
  border-radius: 999px;
  border: 1px solid rgba(246, 207, 134, 0.38);
  background: rgba(246, 207, 134, 0.14);
  color: #ffe3a6;
  font-size: 12px;
  letter-spacing: 2px;
}

.hero-hello {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: 2.5px;
  line-height: 1.3;
  text-shadow: 0 4px 18px rgba(0, 0, 0, 0.25);
}

.hero-sub {
  margin-top: 9px;
  font-size: 13px;
  letter-spacing: 0.8px;
  color: rgba(255, 255, 255, 0.78);
}

.hero-art {
  position: absolute;
  right: 0;
  bottom: 0;
  height: 100%;
  width: 440px;
  pointer-events: none;
}

/* ---------------- 统计卡片（带图标） ---------------- */
.dash-stat {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px;
}

.dash-stat .stat-icon {
  flex: none;
  width: 48px;
  height: 48px;
  display: grid;
  place-items: center;
  border-radius: 14px;
  background: var(--tone-soft);
  color: var(--tone-ink);
  font-size: 23px;
}

.dash-stat .stat-body {
  position: relative;
  z-index: 1;
  min-width: 0;
}

.dash-stat .label {
  margin-bottom: 1px;
}

.dash-stat .value {
  margin-top: 0;
  white-space: nowrap;
}

.rate {
  font-weight: 600;
  color: var(--gold-deep);
}

/* ---------------- 待办与公告 ---------------- */
.empty-tip {
  padding: 14px 0;
  color: var(--ink-3);
  font-size: 13px;
}

.todo-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 11px 4px;
  border-bottom: 1px dashed var(--line-soft);
  font-size: 13.5px;
  color: var(--ink-2);
  border-radius: 8px;
  transition: background 0.2s ease;
}

.todo-item:hover {
  background: #faf8f1;
}

.todo-item:last-child {
  border-bottom: none;
}

.todo-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.todo-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--brand);
  box-shadow: 0 0 0 4px rgba(22, 120, 90, 0.12);
}

.todo-dot.subsidy {
  background: var(--gold);
  box-shadow: 0 0 0 4px rgba(217, 151, 43, 0.14);
}

.todo-dot.leave {
  background: #3a7ca5;
  box-shadow: 0 0 0 4px rgba(58, 124, 165, 0.14);
}

.todo-count {
  min-width: 34px;
  padding: 2px 10px;
  border-radius: 999px;
  text-align: center;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--gold-deep);
  background: var(--gold-soft);
  font-variant-numeric: tabular-nums;
}

.notice-item {
  padding: 10px 4px;
  border-bottom: 1px dashed var(--line-soft);
  border-radius: 8px;
  transition: background 0.2s ease;
}

.notice-item:hover {
  background: #faf8f1;
}

.notice-item:last-child {
  border-bottom: none;
}

.notice-title {
  font-size: 13.5px;
  color: var(--ink);
  line-height: 1.65;
}

.notice-time {
  font-size: 12px;
  margin-top: 3px;
}
</style>
