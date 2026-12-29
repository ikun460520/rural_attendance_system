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
          面向乡镇人社所与村级专干的日常管理平台，覆盖岗位设置、人员档案、
          出勤登记、请假审批、补贴核算与发放全流程。
        </p>
        <ul class="feature">
          <li>按岗位规定时间签到签退，自动判定迟到与早退</li>
          <li>月度考勤自动汇总，补贴金额按出勤天数核算</li>
          <li>补贴提交、审批、发放三段留痕，可追溯</li>
        </ul>
        <div class="foot">数据仅限本镇范围内使用</div>
      </section>

      <section class="auth-card">
        <h2>欢迎回来</h2>
        <p class="sub">请使用乡镇或村级分配的账号登录</p>

        <el-form :model="form" @submit.prevent="submit">
          <el-form-item>
            <el-input
              v-model="form.username"
              size="large"
              placeholder="登录账号"
              :prefix-icon="User"
              clearable
            />
          </el-form-item>
          <el-form-item>
            <el-input
              v-model="form.password"
              size="large"
              type="password"
              placeholder="登录密码"
              :prefix-icon="Lock"
              show-password
              @keyup.enter="submit"
            />
          </el-form-item>
          <el-button
            type="primary"
            size="large"
            class="auth-submit"
            :loading="loading"
            @click="submit"
          >
            登录
          </el-button>
        </el-form>

        <div class="auth-switch">
          还没有账号？<el-link type="primary" :underline="false" @click="router.push('/register')">立即注册</el-link>
        </div>

        <div class="demo">
          <div class="demo-title">演示账号<span>点击可自动填入</span></div>
          <div class="demo-row" @click="fill('admin', 'admin123')">
            <span>乡镇管理员</span><code>admin / admin123</code>
          </div>
          <div class="demo-row" @click="fill('supervisor1', 'sup123')">
            <span>村级专干</span><code>supervisor1 / sup123</code>
          </div>
          <div class="demo-row" @click="fill('zhangsan', '123456')">
            <span>公益岗人员</span><code>zhangsan / 123456</code>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'
import SceneryBg from '../components/SceneryBg.vue'
import '../styles/auth.css'

const router = useRouter()
const store = useUserStore()
const loading = ref(false)
const form = reactive({ username: '', password: '' })

function fill(username, password) {
  form.username = username
  form.password = password
}

async function submit() {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入账号与密码')
    return
  }
  loading.value = true
  try {
    await store.login(form.username, form.password)
    ElMessage.success('登录成功')
    router.push('/dashboard')
  } catch (error) {
    ElMessage.error(error.response?.data?.msg || '登录失败')
  } finally {
    loading.value = false
  }
}
</script>
