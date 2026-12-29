<template>
  <div>
    <h2 class="page-title">人员档案</h2>
    <p class="page-desc">登记公益岗人员基本信息、困难类型与银行账户，用于补贴发放核对</p>

    <div class="panel">
      <div class="panel-head">
        <h3>人员清单</h3>
        <div class="toolbar">
          <el-input
            v-model="keyword"
            placeholder="姓名或身份证号"
            size="small"
            clearable
            style="width: 190px"
            @keyup.enter="load"
            @clear="load"
          />
          <el-select v-model="villageFilter" placeholder="全部村" size="small" clearable style="width: 130px" @change="load">
            <el-option v-for="v in villages" :key="v.id" :label="v.name" :value="v.id" />
          </el-select>
          <el-button size="small" @click="load">查询</el-button>
          <el-button v-if="store.canManage" size="small" type="primary" @click="openCreate">
            新增人员
          </el-button>
        </div>
      </div>

      <el-table :data="workers" size="small" style="width: 100%">
        <el-table-column prop="real_name" label="姓名" width="90" />
        <el-table-column prop="village_name" label="所属村" width="110" />
        <el-table-column prop="gender" label="性别" width="60" align="center" />
        <el-table-column prop="id_card" label="身份证号" width="175" />
        <el-table-column prop="poverty_type" label="困难类型" width="95" />
        <el-table-column prop="household_size" label="家庭人口" width="90" align="center" />
        <el-table-column prop="position_name" label="在岗岗位" min-width="120">
          <template #default="{ row }">
            <span v-if="row.position_name">{{ row.position_name }}</span>
            <el-tag v-else size="small" type="info" effect="plain">未分配</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="phone" label="联系电话" width="120" />
        <el-table-column v-if="store.canManage" label="操作" width="100">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="visible" :title="editing ? '编辑人员' : '新增人员'" width="600px">
      <el-form :model="form" label-width="100px">
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="姓名">
              <el-input v-model="form.real_name" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="登录账号">
              <el-input v-model="form.username" :disabled="editing" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="身份证号">
              <el-input v-model="form.id_card" :disabled="editing" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="性别">
              <el-radio-group v-model="form.gender">
                <el-radio value="男">男</el-radio>
                <el-radio value="女">女</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="所属村">
              <el-select v-model="form.village_id" style="width: 100%">
                <el-option v-for="v in villages" :key="v.id" :label="v.name" :value="v.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话">
              <el-input v-model="form.phone" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="家庭人口">
              <el-input-number v-model="form.household_size" :min="1" :max="20" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="困难类型">
              <el-select v-model="form.poverty_type" style="width: 100%">
                <el-option v-for="t in ['脱贫户', '低保户', '残疾人', '一般户']" :key="t" :label="t" :value="t" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="银行卡号">
              <el-input v-model="form.bank_account" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="开户行">
              <el-input v-model="form.bank_name" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item v-if="!editing" label="分配岗位">
          <el-select v-model="form.position_id" clearable placeholder="可暂不分配" style="width: 100%">
            <el-option
              v-for="p in positions"
              :key="p.id"
              :label="`${p.name}（${p.village_name}）`"
              :value="p.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const workers = ref([])
const villages = ref([])
const positions = ref([])
const keyword = ref('')
const villageFilter = ref('')
const visible = ref(false)
const editing = ref(false)

const blank = () => ({
  id: null,
  username: '',
  real_name: '',
  phone: '',
  id_card: '',
  gender: '男',
  household_size: 1,
  poverty_type: '脱贫户',
  bank_account: '',
  bank_name: '中国农业银行青石镇支行',
  village_id: '',
  position_id: '',
  remark: '',
})

const form = ref(blank())

async function load() {
  const params = {}
  if (keyword.value) params.q = keyword.value
  if (villageFilter.value) params.village_id = villageFilter.value
  const { data } = await http.get('/workers', { params })
  workers.value = data
}

async function loadBase() {
  const [v, p] = await Promise.all([
    http.get('/positions/villages'),
    http.get('/positions'),
  ])
  villages.value = v.data
  positions.value = p.data
}

function openCreate() {
  editing.value = false
  form.value = blank()
  visible.value = true
}

function openEdit(row) {
  editing.value = true
  form.value = { ...row, username: row.real_name }
  visible.value = true
}

async function save() {
  try {
    if (editing.value) {
      await http.put(`/workers/${form.value.id}`, {
        real_name: form.value.real_name,
        phone: form.value.phone,
        gender: form.value.gender,
        household_size: form.value.household_size,
        poverty_type: form.value.poverty_type,
        bank_account: form.value.bank_account,
        bank_name: form.value.bank_name,
        village_id: form.value.village_id,
        remark: form.value.remark,
      })
    } else {
      await http.post('/workers', { ...form.value, password: '123456' })
    }
    ElMessage.success('已保存，初始密码为 123456')
    visible.value = false
    await load()
  } catch {
    /* 拦截器已提示 */
  }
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
