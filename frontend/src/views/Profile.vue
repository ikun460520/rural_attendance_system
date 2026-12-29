<template>
  <div>
    <h2 class="page-title">个人中心</h2>
    <p class="page-desc">姓名、联系电话可自行修改；身份证号、性别与困难类型由乡镇管理员核定</p>

    <el-row :gutter="16">
      <el-col :span="14">
        <div class="panel">
          <div class="panel-head">
            <h3>账号信息</h3>
            <el-button type="primary" size="small" :loading="saving" @click="saveProfile">
              保存资料
            </el-button>
          </div>
          <el-form :model="form" label-width="96px">
            <el-form-item label="登录账号">
              <el-input :model-value="profile.username" disabled />
            </el-form-item>
            <el-form-item label="角色">
              <el-input :model-value="profile.role_label" disabled />
            </el-form-item>
            <el-form-item label="姓名">
              <el-input v-model="form.real_name" maxlength="20" placeholder="请输入姓名" />
            </el-form-item>
            <el-form-item label="联系电话">
              <el-input v-model="form.phone" maxlength="11" placeholder="11 位手机号" />
            </el-form-item>
            <el-form-item label="所属村">
              <el-select v-if="canEditVillage" v-model="form.village_id" style="width: 100%">
                <el-option v-for="v in villages" :key="v.id" :label="v.name" :value="v.id" />
              </el-select>
              <el-input v-else :model-value="profile.village_name || '未设置'" disabled />
            </el-form-item>
            <el-form-item label="最近登录">
              <el-input :model-value="profile.last_login_at || '首次登录'" disabled />
            </el-form-item>
          </el-form>
        </div>

        <div v-if="profile.worker" class="panel">
          <div class="panel-head">
            <h3>人员档案</h3>
            <span class="muted">共 {{ profile.worker.household_size }} 人</span>
          </div>
          <el-form :model="form" label-width="96px">
            <el-form-item label="身份证号">
              <el-input :model-value="profile.worker.id_card" disabled />
            </el-form-item>
            <el-row :gutter="12">
              <el-col :span="12">
                <el-form-item label="性别">
                  <el-input :model-value="profile.worker.gender" disabled />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="困难类型">
                  <el-input :model-value="profile.worker.poverty_type" disabled />
                </el-form-item>
              </el-col>
            </el-row>
            <el-form-item label="在岗岗位">
              <el-input :model-value="profile.worker.position_name || '未分配'" disabled />
            </el-form-item>
            <el-form-item label="家庭人口">
              <el-input-number v-model="form.household_size" :min="1" :max="20" />
              <span class="hint" style="margin-left: 8px">人</span>
            </el-form-item>
            <el-form-item label="银行卡号">
              <el-input v-model="form.bank_account" maxlength="21" placeholder="用于补贴发放" />
            </el-form-item>
            <el-form-item label="开户行">
              <el-input v-model="form.bank_name" placeholder="如 中国农业银行青石镇支行" />
            </el-form-item>
            <el-form-item label="备注">
              <el-input v-model="form.remark" type="textarea" :rows="2" maxlength="200" show-word-limit />
            </el-form-item>
          </el-form>
        </div>
      </el-col>

      <el-col :span="10">
        <div class="panel">
          <div class="panel-head"><h3>修改密码</h3></div>
          <el-form :model="pwd" label-width="90px">
            <el-form-item label="原密码">
              <el-input v-model="pwd.old_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="新密码">
              <el-input v-model="pwd.new_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="确认新密码">
              <el-input v-model="pwd.confirm_password" type="password" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="changing" @click="changePassword">保存新密码</el-button>
            </el-form-item>
          </el-form>
          <div class="hint">
            密码长度不少于 6 位。修改成功后当前登录状态仍然有效，下次登录请使用新密码。
          </div>
        </div>

        <div class="panel">
          <div class="panel-head"><h3>修改说明</h3></div>
          <ul class="tips">
            <li>联系电话用于日常通知，建议填写常用手机号</li>
            <li>银行卡号与开户行是补贴发放的依据，填写后请核对无误</li>
            <li>姓名、身份证号、困难类型由乡镇人社所统一维护</li>
            <li>岗位调整由村级专干在岗位管理中办理</li>
          </ul>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const profile = ref({})
const saving = ref(false)
const changing = ref(false)

const form = reactive({
  real_name: '',
  phone: '',
  village_id: null,
  household_size: 1,
  bank_account: '',
  bank_name: '',
  remark: '',
})

const pwd = reactive({
  old_password: '',
  new_password: '',
  confirm_password: '',
})

const villages = ref([])
const canEditVillage = computed(() => ['admin', 'supervisor'].includes(profile.value.role))

function fill(data) {
  profile.value = data
  form.real_name = data.real_name || ''
  form.phone = data.phone || ''
  form.village_id = data.village_id || null
  const worker = data.worker || {}
  form.household_size = worker.household_size || 1
  form.bank_account = worker.bank_account || ''
  form.bank_name = worker.bank_name || ''
  form.remark = worker.remark || ''
}

async function saveProfile() {
  if (!form.real_name || form.real_name.trim().length < 2) {
    ElMessage.error('姓名至少两个字')
    return
  }
  if (form.phone && !/^1[3-9]\d{9}$/.test(form.phone)) {
    ElMessage.error('联系电话应为 11 位手机号')
    return
  }
  saving.value = true
  try {
    const payload = {
      real_name: form.real_name.trim(),
      phone: form.phone,
      household_size: form.household_size,
      bank_account: form.bank_account,
      bank_name: form.bank_name,
      remark: form.remark,
    }
    if (canEditVillage.value) {
      payload.village_id = form.village_id
    }
    const { data } = await http.put('/auth/profile', payload)
    ElMessage.success(data.msg || '资料已保存')
    fill(data)
    localStorage.setItem('user', JSON.stringify(data))
    store.profile = data
  } finally {
    saving.value = false
  }
}

async function changePassword() {
  if (pwd.new_password !== pwd.confirm_password) {
    ElMessage.error('两次输入的新密码不一致')
    return
  }
  if (pwd.new_password.length < 6) {
    ElMessage.error('新密码长度不能少于 6 位')
    return
  }
  changing.value = true
  try {
    await http.post('/auth/password', {
      old_password: pwd.old_password,
      new_password: pwd.new_password,
    })
    ElMessage.success('密码已修改')
    pwd.old_password = ''
    pwd.new_password = ''
    pwd.confirm_password = ''
  } finally {
    changing.value = false
  }
}

onMounted(async () => {
  fill(await store.refreshProfile())
  if (canEditVillage.value) {
    const { data } = await http.get('/positions/villages')
    villages.value = data
  }
})
</script>

<style scoped>
.hint {
  font-size: 12px;
  color: #9ca3af;
  line-height: 1.8;
  margin-top: 2px;
}

.tips {
  margin: 0;
  padding-left: 18px;
  font-size: 13px;
  color: #4b5563;
  line-height: 2;
}
</style>
