import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/Login.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('../views/Register.vue'),
    meta: { public: true, title: '注册' },
  },
  {
    path: '/',
    component: () => import('../views/Layout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'dashboard', component: () => import('../views/Dashboard.vue'), meta: { title: '工作台' } },
      { path: 'attendance', name: 'attendance', component: () => import('../views/Attendance.vue'), meta: { title: '考勤打卡' } },
      { path: 'leave', name: 'leave', component: () => import('../views/Leave.vue'), meta: { title: '请假管理' } },
      { path: 'subsidy', name: 'subsidy', component: () => import('../views/Subsidy.vue'), meta: { title: '补贴管理' } },
      { path: 'positions', name: 'positions', component: () => import('../views/Positions.vue'), meta: { title: '岗位管理', roles: ['admin', 'supervisor'] } },
      { path: 'workers', name: 'workers', component: () => import('../views/Workers.vue'), meta: { title: '人员档案' } },
      { path: 'reports', name: 'reports', component: () => import('../views/Reports.vue'), meta: { title: '统计报表' } },
      { path: 'notices', name: 'notices', component: () => import('../views/Notices.vue'), meta: { title: '通知公告' } },
      { path: 'profile', name: 'profile', component: () => import('../views/Profile.vue'), meta: { title: '个人中心' } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  if (!to.meta.public && !token) {
    return { name: 'login' }
  }
  if (['login', 'register'].includes(to.name) && token) {
    return { name: 'dashboard' }
  }

  const raw = localStorage.getItem('user')
  if (raw && to.meta.roles) {
    const profile = JSON.parse(raw)
    if (!to.meta.roles.includes(profile.role)) {
      return { name: 'dashboard' }
    }
  }
  return true
})

router.afterEach((to) => {
  document.title = to.meta.title
    ? `${to.meta.title} - 农村公益岗位考勤与补贴管理系统`
    : '农村公益岗位考勤与补贴管理系统'
})

export default router
