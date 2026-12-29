<template>
  <div>
    <h2 class="page-title">统计报表</h2>
    <p class="page-desc">按月汇总出勤与补贴情况，供乡镇人社所核对发放数据</p>

    <div class="panel">
      <div class="panel-head">
        <h3>查询条件</h3>
        <el-date-picker
          v-model="month"
          type="month"
          value-format="YYYY-MM"
          size="small"
          style="width: 140px"
          @change="loadAll"
        />
      </div>

      <div class="stat-row" style="margin-bottom: 0">
        <div class="stat-card">
          <div class="label">补贴总额</div>
          <div class="value">{{ subsidyTotal }}<span class="unit">元</span></div>
        </div>
        <div class="stat-card">
          <div class="label">涉及人数</div>
          <div class="value">{{ attendanceRows.length }}<span class="unit">人</span></div>
        </div>
        <div class="stat-card">
          <div class="label">出勤总天数</div>
          <div class="value">{{ totalDays }}<span class="unit">天</span></div>
        </div>
        <div class="stat-card">
          <div class="label">异常考勤</div>
          <div class="value">{{ abnormalCount }}<span class="unit">次</span></div>
        </div>
      </div>
    </div>

    <el-row :gutter="16">
      <el-col :span="12">
        <div class="panel">
          <div class="panel-head"><h3>考勤状态构成</h3></div>
          <div v-for="item in statusRows" :key="item.status" class="bar-row">
            <span class="bar-label">{{ item.label }}</span>
            <div class="bar-track">
              <div
                class="bar-fill"
                :style="{ width: percent(item.value) + '%', background: colorOf(item.status) }"
              />
            </div>
            <span class="bar-value">{{ item.value }}</span>
          </div>
          <div v-if="!statusRows.length" class="muted">暂无数据</div>
        </div>
      </el-col>

      <el-col :span="12">
        <div class="panel">
          <div class="panel-head"><h3>近六个月补贴趋势</h3></div>
          <div class="trend">
            <div v-for="point in trend" :key="point.month" class="trend-col">
              <div class="trend-bar-wrap">
                <div class="trend-bar" :style="{ height: trendHeight(point.amount) + '%' }" />
              </div>
              <div class="trend-value">{{ point.amount }}</div>
              <div class="trend-label">{{ point.month.slice(5) }} 月</div>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>

    <div class="panel">
      <div class="panel-head">
        <h3>人员考勤汇总</h3>
        <span class="muted">{{ month }}</span>
      </div>
      <el-table :data="attendanceRows" size="small" style="width: 100%">
        <el-table-column prop="worker_name" label="人员" width="90" />
        <el-table-column prop="village_name" label="所属村" width="110" />
        <el-table-column prop="position_name" label="岗位" min-width="120" />
        <el-table-column prop="days" label="出勤天数" width="90" align="right" />
        <el-table-column prop="minutes" label="总工时(分)" width="100" align="right" />
        <el-table-column prop="normal" label="正常" width="70" align="right" />
        <el-table-column prop="late" label="迟到" width="70" align="right" />
        <el-table-column prop="early" label="早退" width="70" align="right" />
        <el-table-column prop="leave" label="请假" width="70" align="right" />
        <el-table-column prop="absent" label="缺勤" width="70" align="right" />
      </el-table>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h3>各村补贴发放</h3>
        <span class="muted">合计 {{ subsidyTotal }} 元</span>
      </div>
      <el-table :data="subsidyRows" size="small" style="width: 100%">
        <el-table-column prop="village_name" label="行政村" width="130" />
        <el-table-column prop="people" label="涉及人数" width="100" align="right" />
        <el-table-column prop="days" label="出勤天数" width="110" align="right" />
        <el-table-column prop="amount" label="应发金额(元)" width="130" align="right" />
        <el-table-column prop="paid" label="已发金额(元)" width="130" align="right" />
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import http from '../api'

const month = ref(new Date().toISOString().slice(0, 7))
const attendanceRows = ref([])
const subsidyRows = ref([])
const subsidyTotal = ref(0)
const statusRows = ref([])
const trend = ref([])

const totalDays = computed(() =>
  attendanceRows.value.reduce((sum, row) => sum + row.days, 0)
)

const abnormalCount = computed(() =>
  attendanceRows.value.reduce((sum, row) => sum + row.late + row.early + row.absent, 0)
)

const maxTrend = computed(() => {
  const values = trend.value.map((item) => item.amount)
  return Math.max(...values, 1)
})

const maxStatus = computed(() => {
  const values = statusRows.value.map((item) => item.value)
  return Math.max(...values, 1)
})

function percent(value) {
  return Math.round((value / maxStatus.value) * 100)
}

function trendHeight(value) {
  return Math.round((value / maxTrend.value) * 100)
}

function colorOf(status) {
  return {
    normal: '#16785a',
    late: '#d9972b',
    early: '#d9843b',
    leave: '#3a7ca5',
    absent: '#c0453a',
  }[status] || '#94a3b8'
}

async function loadAll() {
  const params = { month: month.value }
  const [att, sub, stat, tr] = await Promise.all([
    http.get('/reports/attendance', { params }),
    http.get('/reports/subsidy', { params }),
    http.get('/reports/status', { params }),
    http.get('/reports/trend'),
  ])
  attendanceRows.value = att.data.rows
  subsidyRows.value = sub.data.rows
  subsidyTotal.value = sub.data.total
  statusRows.value = stat.data.rows
  trend.value = tr.data.points
}

onMounted(loadAll)
</script>

<style scoped>
.bar-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.bar-label {
  width: 44px;
  font-size: 13px;
  color: #4b5563;
}

.bar-track {
  flex: 1;
  height: 16px;
  background: #f5f2e8;
  border-radius: 999px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 999px;
  transition: width 0.3s;
}

.bar-value {
  width: 40px;
  text-align: right;
  font-size: 13px;
  color: #1f2a37;
}

.trend {
  display: flex;
  align-items: flex-end;
  gap: 14px;
  height: 190px;
  padding-top: 10px;
}

.trend-col {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
}

.trend-bar-wrap {
  flex: 1;
  width: 100%;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.trend-bar {
  width: 55%;
  min-height: 3px;
  background: linear-gradient(180deg, #46ad8c, #16785a);
  border-radius: 6px 6px 2px 2px;
}

.trend-value {
  font-size: 12px;
  color: #1f2a37;
  margin-top: 6px;
}

.trend-label {
  font-size: 12px;
  color: #9ca3af;
}
</style>
