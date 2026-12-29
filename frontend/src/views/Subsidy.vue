<template>
  <div>
    <h2 class="page-title">补贴管理</h2>
    <p class="page-desc">
      按月度考勤自动核算补贴金额，经村级专干提交、乡镇管理员审批后发放
    </p>

    <div class="panel">
      <div class="panel-head">
        <h3>核算与审批</h3>
        <div class="toolbar">
          <el-date-picker
            v-model="month"
            type="month"
            value-format="YYYY-MM"
            size="small"
            style="width: 140px"
            @change="load"
          />
          <template v-if="store.canManage">
            <el-button size="small" type="primary" :loading="loading" @click="calculate">
              重新核算
            </el-button>
            <el-button size="small" @click="submitAll">批量提交</el-button>
            <el-button size="small" type="success" @click="batch('approve')">批量审批</el-button>
            <el-button size="small" type="warning" @click="batch('pay')">批量发放</el-button>
          </template>
        </div>
      </div>

      <div class="stat-row" style="margin-bottom: 0">
        <div class="stat-card">
          <div class="label">本月补贴总额</div>
          <div class="value">{{ total }}<span class="unit">元</span></div>
        </div>
        <div class="stat-card">
          <div class="label">记录条数</div>
          <div class="value">{{ rows.length }}<span class="unit">条</span></div>
        </div>
        <div class="stat-card">
          <div class="label">待审批</div>
          <div class="value">{{ countBy('submitted') }}<span class="unit">条</span></div>
        </div>
        <div class="stat-card">
          <div class="label">已发放</div>
          <div class="value">{{ countBy('paid') }}<span class="unit">条</span></div>
        </div>
      </div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h3>补贴明细</h3>
        <span class="muted">金额 = 出勤天数 × 日补贴，不超过岗位月度封顶</span>
      </div>

      <el-table
        :data="rows"
        size="small"
        style="width: 100%"
        @selection-change="(rows) => (selected = rows)"
      >
        <el-table-column v-if="store.canManage" type="selection" width="42" />
        <el-table-column prop="worker_name" label="人员" width="90" />
        <el-table-column prop="village_name" label="所属村" width="110" />
        <el-table-column prop="position_name" label="岗位" min-width="120" />
        <el-table-column prop="attend_days" label="出勤天数" width="90" align="right" />
        <el-table-column prop="total_minutes" label="总工时(分)" width="100" align="right" />
        <el-table-column prop="daily_rate" label="日补贴" width="85" align="right" />
        <el-table-column label="补贴金额" width="100" align="right">
          <template #default="{ row }">
            <strong>{{ row.amount }}</strong>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="tagType(row.status)" size="small">{{ row.status_label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column v-if="store.canManage" label="操作" width="150">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'submitted'"
              link
              type="success"
              size="small"
              @click="review(row, 'approve')"
            >通过</el-button>
            <el-button
              v-if="row.status === 'submitted'"
              link
              type="danger"
              size="small"
              @click="review(row, 'reject')"
            >驳回</el-button>
            <el-button
              v-if="row.status === 'approved'"
              link
              type="warning"
              size="small"
              @click="review(row, 'pay')"
            >发放</el-button>
            <el-button link type="primary" size="small" @click="showLogs(row)">流水</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="logVisible" title="审批流水" width="520px">
      <el-timeline>
        <el-timeline-item
          v-for="log in logs"
          :key="log.id"
          :timestamp="log.created_at"
        >
          <strong>{{ actionLabel(log.action) }}</strong>　{{ log.operator_name }}
          <div class="muted" style="font-size: 12.5px">{{ log.note }}</div>
        </el-timeline-item>
      </el-timeline>
      <div v-if="!logs.length" class="muted">暂无流水记录</div>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const month = ref(new Date().toISOString().slice(0, 7))
const rows = ref([])
const total = ref(0)
const selected = ref([])
const loading = ref(false)
const logs = ref([])
const logVisible = ref(false)

function tagType(status) {
  return {
    draft: 'info',
    submitted: 'warning',
    approved: 'success',
    paid: 'success',
    rejected: 'danger',
  }[status] || 'info'
}

function countBy(status) {
  return rows.value.filter((row) => row.status === status).length
}

function actionLabel(action) {
  return { submit: '提交审批', approve: '审批通过', reject: '审批驳回', pay: '标记发放' }[action] || action
}

async function load() {
  const { data } = await http.get('/subsidy', { params: { month: month.value } })
  rows.value = data.rows
  total.value = data.total
}

async function calculate() {
  loading.value = true
  try {
    const { data } = await http.post('/subsidy/calculate', { month: month.value })
    ElMessage.success(data.msg)
    await load()
  } finally {
    loading.value = false
  }
}

async function submitAll() {
  const { data } = await http.post('/subsidy/submit', { month: month.value })
  ElMessage.success(data.msg)
  await load()
}

async function review(row, action) {
  const label = { approve: '通过', reject: '驳回', pay: '发放' }[action]
  try {
    await ElMessageBox.confirm(`确定要${label} ${row.worker_name} 的补贴记录吗？`, '确认', {
      type: 'warning',
    })
  } catch {
    return
  }
  await http.post(`/subsidy/review/${row.id}`, { action, note: '按流程处理' })
  ElMessage.success('处理完成')
  await load()
}

async function batch(action) {
  if (!selected.value.length) {
    ElMessage.warning('请先勾选需要处理的记录')
    return
  }
  const ids = selected.value.map((row) => row.id)
  const { data } = await http.post('/subsidy/batch-review', { ids, action, note: '批量处理' })
  ElMessage.success(data.msg)
  await load()
}

async function showLogs(row) {
  const { data } = await http.get(`/subsidy/${row.id}/logs`)
  logs.value = data
  logVisible.value = true
}

onMounted(load)
</script>

<style scoped>
.toolbar {
  display: flex;
  gap: 8px;
  align-items: center;
}
</style>
