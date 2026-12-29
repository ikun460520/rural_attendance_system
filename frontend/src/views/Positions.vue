<template>
  <div>
    <h2 class="page-title">岗位管理</h2>
    <p class="page-desc">设置公益岗位的补贴标准、工作时间与人员名额，并完成人员岗位分配</p>

    <el-tabs v-model="tab">
      <el-tab-pane label="岗位列表" name="list">
        <div class="panel">
          <div class="panel-head">
            <h3>岗位清单</h3>
            <div class="toolbar">
              <el-select v-model="villageFilter" placeholder="全部村" size="small" clearable style="width: 130px" @change="load">
                <el-option v-for="v in villages" :key="v.id" :label="v.name" :value="v.id" />
              </el-select>
              <el-button v-if="store.isAdmin" size="small" type="primary" @click="openCreate">
                新增岗位
              </el-button>
            </div>
          </div>

          <el-table :data="positions" size="small" style="width: 100%">
            <el-table-column prop="code" label="编码" width="80" />
            <el-table-column prop="name" label="岗位名称" min-width="130" />
            <el-table-column prop="village_name" label="所属村" width="110" />
            <el-table-column prop="category" label="类别" width="80" />
            <el-table-column label="工作时间" width="150">
              <template #default="{ row }">
                {{ row.start_time }} - {{ row.end_time }}
              </template>
            </el-table-column>
            <el-table-column label="日补贴" width="90" align="right">
              <template #default="{ row }">{{ row.daily_rate }} 元</template>
            </el-table-column>
            <el-table-column label="月度封顶" width="95" align="right">
              <template #default="{ row }">{{ row.monthly_cap }} 元</template>
            </el-table-column>
            <el-table-column label="在岗/名额" width="95" align="center">
              <template #default="{ row }">{{ row.occupied }} / {{ row.quota }}</template>
            </el-table-column>
            <el-table-column label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.status === 'active' ? 'success' : 'info'" size="small">
                  {{ row.status_label }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column v-if="store.isAdmin" label="操作" width="110">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
                <el-button link type="danger" size="small" @click="remove(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      <el-tab-pane label="岗位分配" name="assign">
        <div class="panel">
          <div class="panel-head">
            <h3>人员岗位分配</h3>
            <el-button size="small" type="primary" @click="openAssign">新增分配</el-button>
          </div>
          <el-table :data="assignments" size="small" style="width: 100%">
            <el-table-column prop="worker_name" label="人员" width="100" />
            <el-table-column prop="position_name" label="岗位" min-width="130" />
            <el-table-column prop="village_name" label="所属村" width="110" />
            <el-table-column prop="start_date" label="上岗日期" width="110" />
            <el-table-column label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.status === 'active' ? 'success' : 'info'" size="small">
                  {{ row.status_label }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="90">
              <template #default="{ row }">
                <el-button
                  v-if="row.status === 'active'"
                  link
                  type="danger"
                  size="small"
                  @click="removeAssignment(row)"
                >解除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑岗位' : '新增岗位'" width="560px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="岗位名称">
          <el-input v-model="form.name" placeholder="如 村道保洁员" />
        </el-form-item>
        <el-form-item label="岗位编码">
          <el-input v-model="form.code" :disabled="editing" placeholder="如 P00X" />
        </el-form-item>
        <el-form-item label="所属村">
          <el-select v-model="form.village_id" style="width: 100%">
            <el-option v-for="v in villages" :key="v.id" :label="v.name" :value="v.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="岗位类别">
          <el-select v-model="form.category" style="width: 100%">
            <el-option v-for="c in ['保洁', '绿化', '巡护', '治安', '助老', '管护']" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item label="日补贴">
          <el-input-number v-model="form.daily_rate" :min="0" :precision="2" />
          <span class="muted" style="margin-left: 8px">元 / 天</span>
        </el-form-item>
        <el-form-item label="月度封顶">
          <el-input-number v-model="form.monthly_cap" :min="0" :precision="2" />
          <span class="muted" style="margin-left: 8px">元 / 月</span>
        </el-form-item>
        <el-form-item label="工作时间">
          <el-time-select v-model="form.start_time" start="05:00" end="22:00" step="00:30" style="width: 120px" />
          <span style="margin: 0 6px">至</span>
          <el-time-select v-model="form.end_time" start="05:00" end="23:00" step="00:30" style="width: 120px" />
        </el-form-item>
        <el-form-item label="工作日">
          <el-checkbox-group v-model="weekdays">
            <el-checkbox v-for="d in weekOptions" :key="d.value" :value="d.value" :label="d.value">
              {{ d.label }}
            </el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="最低工时">
          <el-input-number v-model="form.min_minutes" :min="0" :step="30" />
          <span class="muted" style="margin-left: 8px">分钟</span>
        </el-form-item>
        <el-form-item label="人员名额">
          <el-input-number v-model="form.quota" :min="1" />
          <span class="muted" style="margin-left: 8px">人</span>
        </el-form-item>
        <el-form-item label="岗位说明">
          <el-input v-model="form.description" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="assignVisible" title="新增岗位分配" width="460px">
      <el-form :model="assignForm" label-width="90px">
        <el-form-item label="人员">
          <el-select v-model="assignForm.worker_id" filterable style="width: 100%">
            <el-option
              v-for="w in freeWorkers"
              :key="w.id"
              :label="`${w.real_name}（${w.village_name}）`"
              :value="w.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="岗位">
          <el-select v-model="assignForm.position_id" style="width: 100%">
            <el-option
              v-for="p in positions"
              :key="p.id"
              :label="`${p.name}（${p.village_name}）`"
              :value="p.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="上岗日期">
          <el-date-picker v-model="assignForm.start_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="assignVisible = false">取消</el-button>
        <el-button type="primary" @click="saveAssign">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const tab = ref('list')
const positions = ref([])
const assignments = ref([])
const villages = ref([])
const workers = ref([])
const villageFilter = ref('')
const dialogVisible = ref(false)
const assignVisible = ref(false)
const editing = ref(false)
const weekdays = ref([1, 2, 3, 4, 5])

const weekOptions = [
  { value: 1, label: '一' },
  { value: 2, label: '二' },
  { value: 3, label: '三' },
  { value: 4, label: '四' },
  { value: 5, label: '五' },
  { value: 6, label: '六' },
  { value: 7, label: '日' },
]

const blank = () => ({
  id: null,
  name: '',
  code: '',
  village_id: '',
  category: '保洁',
  daily_rate: 80,
  monthly_cap: 2080,
  start_time: '08:00',
  end_time: '12:00',
  min_minutes: 240,
  quota: 3,
  description: '',
})

const form = ref(blank())
const assignForm = ref({ worker_id: '', position_id: '', start_date: '' })

const freeWorkers = computed(() =>
  workers.value.filter((worker) => !worker.position_id)
)

async function load() {
  const params = villageFilter.value ? { village_id: villageFilter.value } : {}
  const [pos, assign] = await Promise.all([
    http.get('/positions', { params }),
    http.get('/positions/assignments'),
  ])
  positions.value = pos.data
  assignments.value = assign.data
}

async function loadBase() {
  const [v, w] = await Promise.all([
    http.get('/positions/villages'),
    http.get('/workers'),
  ])
  villages.value = v.data
  workers.value = w.data
}

function openCreate() {
  editing.value = false
  form.value = blank()
  weekdays.value = [1, 2, 3, 4, 5]
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = true
  form.value = { ...row }
  weekdays.value = (row.work_weekdays || '1,2,3,4,5').split(',').map(Number)
  dialogVisible.value = true
}

async function save() {
  const payload = { ...form.value, work_weekdays: weekdays.value.join(',') }
  try {
    if (editing.value) {
      await http.put(`/positions/${payload.id}`, payload)
    } else {
      await http.post('/positions', payload)
    }
    ElMessage.success('已保存')
    dialogVisible.value = false
    await load()
  } catch {
    /* 错误提示由拦截器处理 */
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确定删除岗位 ${row.name} 吗？`, '确认', { type: 'warning' })
  } catch {
    return
  }
  await http.delete(`/positions/${row.id}`)
  ElMessage.success('已删除')
  await load()
}

function openAssign() {
  assignForm.value = { worker_id: '', position_id: '', start_date: '' }
  assignVisible.value = true
}

async function saveAssign() {
  try {
    await http.post('/positions/assignments', assignForm.value)
    ElMessage.success('分配成功')
    assignVisible.value = false
    await load()
    await loadBase()
  } catch {
    /* 忽略 */
  }
}

async function removeAssignment(row) {
  try {
    await ElMessageBox.confirm(`确定解除 ${row.worker_name} 的岗位吗？`, '确认', { type: 'warning' })
  } catch {
    return
  }
  await http.delete(`/positions/assignments/${row.id}`)
  ElMessage.success('已解除')
  await load()
  await loadBase()
}

onMounted(async () => {
  await loadBase()
  await load()
})
</script>

<style scoped>
.toolbar {
  display: flex;
  gap: 8px;
  align-items: center;
}
</style>
