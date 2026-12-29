<template>
  <div>
    <h2 class="page-title">考勤打卡</h2>
    <p class="page-desc">按岗位规定时间签到，下班时签退，系统自动计算工时并判定考勤状态</p>

    <div class="panel" v-if="store.isWorker">
      <div class="panel-head">
        <h3>今日考勤</h3>
        <span class="muted">{{ today.date }}</span>
      </div>

      <div v-if="!today.position" class="muted">当前账号尚未分配岗位，请联系村级专干</div>

      <template v-else>
        <el-descriptions :column="3" border size="small" style="margin-bottom: 16px">
          <el-descriptions-item label="岗位">{{ today.position.name }}</el-descriptions-item>
          <el-descriptions-item label="所属村">{{ today.position.village_name }}</el-descriptions-item>
          <el-descriptions-item label="规定时间">
            {{ today.position.start_time }} - {{ today.position.end_time }}
          </el-descriptions-item>
          <el-descriptions-item label="签到时间">
            {{ today.record?.check_in_at || '未签到' }}
          </el-descriptions-item>
          <el-descriptions-item label="签退时间">
            {{ today.record?.check_out_at || '未签退' }}
          </el-descriptions-item>
          <el-descriptions-item label="考勤状态">
            <el-tag v-if="today.record" :type="tagType(today.record.status)" size="small">
              {{ today.record.status_label }}
            </el-tag>
            <span v-else class="muted">—</span>
          </el-descriptions-item>
        </el-descriptions>

        <el-alert
          v-if="message"
          :title="message"
          :type="messageType"
          show-icon
          :closable="false"
          style="margin-bottom: 16px"
        />

        <div class="actions">
          <el-button
            type="primary"
            size="large"
            :disabled="!today.can_check_in"
            :loading="loading"
            @click="checkIn"
          >
            签到
          </el-button>
          <el-button
            type="success"
            size="large"
            :disabled="!today.can_check_out"
            :loading="loading"
            @click="checkOut"
          >
            签退
          </el-button>
          <span class="muted" style="margin-left: 8px">
            今日工时：{{ today.record?.work_minutes || 0 }} 分钟
          </span>
        </div>
      </template>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h3>{{ store.isWorker ? '我的考勤记录' : '考勤记录' }}</h3>
        <div class="filters">
          <el-date-picker
            v-model="month"
            type="month"
            value-format="YYYY-MM"
            placeholder="选择月份"
            size="small"
            style="width: 140px"
            @change="loadRecords"
          />
          <el-select
            v-model="status"
            placeholder="全部状态"
            size="small"
            clearable
            style="width: 120px"
            @change="loadRecords"
          >
            <el-option label="正常" value="normal" />
            <el-option label="迟到" value="late" />
            <el-option label="早退" value="early" />
            <el-option label="请假" value="leave" />
            <el-option label="缺勤" value="absent" />
          </el-select>
        </div>
      </div>

      <el-table :data="records" size="small" style="width: 100%">
        <el-table-column v-if="!store.isWorker" prop="worker_name" label="人员" width="90" />
        <el-table-column prop="work_date" label="日期" width="105" />
        <el-table-column prop="position_name" label="岗位" min-width="110" />
        <el-table-column label="签到" width="90">
          <template #default="{ row }">{{ timeOf(row.check_in_at) }}</template>
        </el-table-column>
        <el-table-column label="签退" width="90">
          <template #default="{ row }">{{ timeOf(row.check_out_at) }}</template>
        </el-table-column>
        <el-table-column prop="work_minutes" label="工时(分)" width="85" align="right" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="tagType(row.status)" size="small">{{ row.status_label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="审核" width="80">
          <template #default="{ row }">
            <span class="muted">{{ row.review_label }}</span>
          </template>
        </el-table-column>
        <el-table-column v-if="store.canManage" label="操作" width="90">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="review(row)">审核</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="muted" style="margin-top: 10px">
        {{ records.length }} 条记录
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const today = ref({ date: '' })
const records = ref([])
const month = ref(new Date().toISOString().slice(0, 7))
const status = ref('')
const loading = ref(false)
const message = ref('')
const messageType = ref('success')

function timeOf(value) {
  return value ? value.slice(11, 16) : '—'
}

function tagType(value) {
  return { normal: 'success', late: 'warning', early: 'warning', leave: 'info', absent: 'danger' }[value] || 'info'
}

async function loadToday() {
  if (!store.isWorker) return
  const { data } = await http.get('/attendance/today')
  today.value = data
}

async function loadRecords() {
  const { data } = await http.get('/attendance/records', {
    params: { month: month.value, status: status.value || undefined },
  })
  records.value = data.rows
}

async function checkIn() {
  loading.value = true
  try {
    const { data } = await http.post('/attendance/check-in', {})
    message.value = data.notice || '签到成功，请按时完成岗位工作'
    messageType.value = data.notice ? 'warning' : 'success'
    ElMessage.success('签到成功')
    await loadToday()
    await loadRecords()
  } finally {
    loading.value = false
  }
}

async function checkOut() {
  loading.value = true
  try {
    const { data } = await http.post('/attendance/check-out', {})
    message.value = data.notice || `签退成功，本次工时 ${data.record.work_minutes} 分钟`
    messageType.value = data.notice ? 'warning' : 'success'
    ElMessage.success('签退成功')
    await loadToday()
    await loadRecords()
  } finally {
    loading.value = false
  }
}

async function review(row) {
  await http.post(`/attendance/review/${row.id}`, { action: 'pass', note: '村级核实' })
  ElMessage.success('已通过审核')
  await loadRecords()
}

onMounted(async () => {
  await loadToday()
  await loadRecords()
})
</script>

<style scoped>
.actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.filters {
  display: flex;
  gap: 8px;
}
</style>
