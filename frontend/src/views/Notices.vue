<template>
  <div>
    <h2 class="page-title">通知公告</h2>
    <p class="page-desc">发布岗位管理、补贴发放与安全作业等通知，全体人员可见</p>

    <div class="panel">
      <div class="panel-head">
        <h3>公告列表</h3>
        <el-button v-if="store.isAdmin" size="small" type="primary" @click="visible = true">
          发布公告
        </el-button>
      </div>

      <div v-for="notice in rows" :key="notice.id" class="notice">
        <div class="notice-head">
          <div class="notice-title">
            <el-tag v-if="notice.level === '重要'" size="small" type="danger" effect="plain">重要</el-tag>
            <el-tag v-else size="small" effect="plain">普通</el-tag>
            <span>{{ notice.title }}</span>
          </div>
          <div class="notice-meta">
            <span class="muted">{{ notice.author_name }}　{{ notice.created_at }}</span>
            <el-button
              v-if="store.isAdmin"
              link
              type="danger"
              size="small"
              @click="remove(notice)"
            >删除</el-button>
          </div>
        </div>
        <div class="notice-body">{{ notice.content }}</div>
      </div>

      <div v-if="!rows.length" class="muted">暂无公告</div>
    </div>

    <el-dialog v-model="visible" title="发布公告" width="520px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="form.title" maxlength="60" show-word-limit />
        </el-form-item>
        <el-form-item label="级别">
          <el-radio-group v-model="form.level">
            <el-radio value="普通">普通</el-radio>
            <el-radio value="重要">重要</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="form.content" type="textarea" :rows="4" maxlength="500" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="publish">发布</el-button>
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
const visible = ref(false)
const form = ref({ title: '', content: '', level: '普通' })

async function load() {
  const { data } = await http.get('/notices')
  rows.value = data
}

async function publish() {
  try {
    await http.post('/notices', form.value)
    ElMessage.success('已发布')
    visible.value = false
    form.value = { title: '', content: '', level: '普通' }
    await load()
  } catch {
    /* 拦截器已提示 */
  }
}

async function remove(notice) {
  try {
    await ElMessageBox.confirm('确定删除该公告吗？', '确认', { type: 'warning' })
  } catch {
    return
  }
  await http.delete(`/notices/${notice.id}`)
  ElMessage.success('已删除')
  await load()
}

onMounted(load)
</script>

<style scoped>
.notice {
  padding: 14px 0;
  border-bottom: 1px dashed #eef1f4;
}

.notice:last-child {
  border-bottom: none;
}

.notice-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.notice-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: #1f2a37;
}

.notice-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  white-space: nowrap;
}

.notice-body {
  margin-top: 8px;
  font-size: 13.5px;
  line-height: 1.9;
  color: #4b5563;
}
</style>
