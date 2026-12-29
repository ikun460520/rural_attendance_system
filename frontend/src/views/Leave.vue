<template>
  <div>
    <h2 class="page-title">请假管理</h2>
    <p class="page-desc">因病因事无法上岗时提前提交请假申请，经村级专干审批后自动记为请假考勤</p>

    <div class="panel">
      <div class="panel-head">
        <h3>请假记录</h3>
        <div class="toolbar">
          <el-select v-model="status" placeholder="全部状态" size="small" clearable style="width: 120px" @change="load">
            <el-option label="待审批" value="pending" />
            <el-option label="已批准" value="approved" />
            <el-option label="已驳回" value="rejected" />
          </el-select>
          <el-button v-if="store.isWorker" size="small" type="primary" @click="visible = true">
            提交请假
          </el-button>
        </div>
      </div>

      <el-table :data="rows" size="small" style="width: 100%">
        <el-table-column v-if="!store.isWorker" prop="worker_name" label="人员" width="90" />
        <el-table-column prop="village_name" label="所属村" width="110" />
        <el-table-column prop="start_date" label="开始日期" width="105" />
        <el-table-column prop="end_date" label="结束日期" width="105" />
        <el-table-column prop="days" label="天数" width="70" align="center" />
        <el-table-column prop="reason" label="请假事由" min-width="180" />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="tagType(row.status)" size="small">{{ row.status_label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="提交时间" width="140" />
        <el-table-column v-if="store.canManage" label="操作" width="130">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button link type="success" size="small" @click="review(row, 'approve')">批准</el-button>
              <el-button link type="danger" size="small" @click="review(row, 'reject')">驳回</el-button>
            </template>
            <span v-else class="muted">{{ row.review_note || '—' }}</span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="visible" title="提交请假申请" width="480px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="开始日期">
          <el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="请假事由">
          <el-input v-model="form.reason" type="textarea" :rows="3" maxlength="200" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="submit">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const rows = ref([])
const status = ref('')
const visible = ref(false)
const form = ref({ start_date: '', end_date: '', reason: '' })

function tagType(value) {
  return { pending: 'warning', approved: 'success', rejected: 'danger' }[value] || 'info'
}

async function load() {
  const { data } = await http.get('/leave', {
    params: { status: status.value || undefined },
  })
  rows.value = data
}

async function submit() {
  try {
    await http.post('/leave', form.value)
    ElMessage.success('已提交，请等待审批')
    visible.value = false
    form.value = { start_date: '', end_date: '', reason: '' }
    await load()
  } catch {
    /* 拦截器已提示 */
  }
}

async function review(row, action) {
  const label = action === 'approve' ? '批准' : '驳回'
  try {
    await ElMessageBox.confirm(`确定${label} ${row.worker_name} 的请假申请吗？`, '确认', {
      type: 'warning',
    })
  } catch {
    return
  }
  await http.post(`/leave/${row.id}/review`, { action, note: label })
  ElMessage.success('已处理')
  await load()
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
