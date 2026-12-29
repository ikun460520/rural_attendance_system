import { defineStore } from 'pinia'
import http from '../api'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    profile: JSON.parse(localStorage.getItem('user') || 'null'),
  }),

  getters: {
    isLogin: (state) => Boolean(state.token),
    isAdmin: (state) => state.profile?.role === 'admin',
    isSupervisor: (state) => state.profile?.role === 'supervisor',
    isWorker: (state) => state.profile?.role === 'worker',
    canManage: (state) => ['admin', 'supervisor'].includes(state.profile?.role),
    realName: (state) => state.profile?.real_name || '',
    roleLabel: (state) => state.profile?.role_label || '',
  },

  actions: {
    async login(username, password) {
      const { data } = await http.post('/auth/login', { username, password })
      this.token = data.token
      this.profile = data.user
      localStorage.setItem('token', data.token)
      localStorage.setItem('user', JSON.stringify(data.user))
    },

    async register(payload) {
      const { data } = await http.post('/auth/register', payload)
      this.token = data.token
      this.profile = data.user
      localStorage.setItem('token', data.token)
      localStorage.setItem('user', JSON.stringify(data.user))
      return data
    },

    async refreshProfile() {
      const { data } = await http.get('/auth/me')
      this.profile = data
      localStorage.setItem('user', JSON.stringify(data))
      return data
    },

    logout() {
      this.token = ''
      this.profile = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    },
  },
})
