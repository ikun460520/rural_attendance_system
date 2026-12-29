<template>
  <div class="auth-page">
    <SceneryBg />
    <div class="auth-veil" aria-hidden="true"></div>

    <div class="auth-wrap">
      <section class="auth-brand">
        <div class="auth-badge">青石镇人民政府 · 人社所</div>
        <div class="auth-emblem">益</div>
        <h1>农村公益岗位<br /><span class="accent">考勤与补贴</span>管理系统</h1>
        <p class="intro">
          公益岗人员可在此自助注册账号。注册后由村级专干在人员档案中核对身份、
          分配岗位，之后即可签到签退、提交请假、查看本人补贴。
        </p>
        <ul class="feature">
          <li>注册即生成公益岗人员账号，角色固定为人员</li>
          <li>身份证号用于实名登记，重复登记会被拒绝</li>
          <li>岗位由专干分配，未分配时暂时不能签到</li>
        </ul>
        <div class="foot">数据仅限本镇范围内使用</div>
      </section>

      <section class="auth-card wide">
        <h2>人员注册</h2>
        <p class="sub">请填写真实信息，注册后由专干核对</p>

        <el-form :model="form" label-position="top" @submit.prevent="submit">
          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="登录账号">
                <el-input v-model="form.username" placeholder="字母数字下划线" maxlength="20" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="姓名">
                <el-input v-model="form.real_name" placeholder="真实姓名" maxlength="20" />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="所属村">
                <el-select v-model="form.village_id" placeholder="请选择" style="width: 100%">
                  <el-option v-for="v in villages" :key="v.id" :label="v.name" :value="v.id" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="联系电话">
                <el-input v-model="form.phone" placeholder="11 位手机号" maxlength="11" />
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item label="身份证号">
            <el-input v-model="form.id_card" placeholder="15 位或 18 位" maxlength="18" />
          </el-form-item>

          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="登录密码">
                <el-input v-model="form.password" type="password" show-password placeholder="不少于 6 位" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="确认密码">
                <el-input v-model="form.confirm" type="password" show-password placeholder="再输入一次" />
              </el-form-item>
            </el-col>
          </el-row>

          <el-button
            type="primary"
            size="large"
            class="auth-submit"
            :loading="loading"
            @click="submit"
          >
            注册
          </el-button>
        </el-form>

        <div class="auth-switch">
          已有账号？<el-link type="primary" :underline="false" @click="router.push('/login')">返回登录</el-link>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../api'
import { useUserStore } from '../stores/user'
import SceneryBg from '../components/SceneryBg.vue'
import '../styles/auth.css'

const router = useRouter()
const store = useUserStore()
const loading = ref(false)
const villages = ref([])

const form = reactive({
  username: '',
  real_name: '',
  phone: '',
  village_id: null,
  id_card: '',
  password: '',
  confirm: '',
})

onMounted(async () => {
  try {
    const { data } = await http.get('/auth/villages')
    villages.value = data
  } catch {
    /* 忽略，页面仍可填写 */
  }
})

function validate() {
  if (!/^[A-Za-z0-9_]{3,20}$/.test(form.username)) {
    return '登录账号应为 3 到 20 位字母、数字或下划线'
  }
  if (form.real_name.trim().length < 2) return '姓名至少两个字'
  if (!form.village_id) return '请选择所属村'
  if (form.phone && !/^1[3-9]\d{9}$/.test(form.phone)) return '联系电话应为 11 位手机号'
  if (![15, 18].includes(form.id_card.length)) return '身份证号应为 15 位或 18 位'
  if (form.password.length < 6) return '密码长度不能少于 6 位'
  if (form.password !== form.confirm) return '两次输入的密码不一致'
  return ''
}

async function submit() {
  const error = validate()
  if (error) {
    ElMessage.warning(error)
    return
  }
  loading.value = true
  try {
    await store.register({
      username: form.username.trim(),
      real_name: form.real_name.trim(),
      phone: form.phone,
      village_id: form.village_id,
      id_card: form.id_card.trim(),
      password: form.password,
    })
    ElMessage.success('注册成功，已自动登录')
    router.push('/dashboard')
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '注册失败')
  } finally {
    loading.value = false
  }
}
</script>
