// 真实API服务
// 连接远程后端服务器

import request from './request.js'

// 用户相关API
export const userApi = {
  // 用户登录
  async login(code) {
    return request.post('/user/login', { code })
  },

  // 获取用户信息
  async getUserInfo() {
    return request.get('/user/info')
  }
}

// 问卷相关API
export const questionnaireApi = {
  // 获取问卷类别和题目
  async getCategories() {
    return request.get('/questionnaire/categories')
  },

  // 提交问卷答案
  async submitQuestionnaire(answers) {
    return request.post('/answers/submit', { answers })
  },

  // 获取分析报告
  async getReport(reportId) {
    return request.get(`/ai/report`, { report_id: reportId })
  },

  // 获取我的所有报告列表
  async getMyReports() {
    return request.get('/ai/reports')
  }
}

// 打卡相关API
export const checkinApi = {
  // 提交每日打卡
  async submitCheckin(checkinData) {
    return request.post('/daily/log', checkinData)
  },

  // 获取打卡历史
  async getCheckinHistory(limit = 10) {
    return request.get('/daily/logs', { limit })
  },

  // 获取打卡统计
  async getCheckinStats() {
    return request.get('/daily/stats')
  },

  // 获取周报
  async getWeeklyReport() {
    return request.get('/weekly/report')
  },

  // 获取周报列表
  async getWeeklyReports() {
    return request.get('/weekly/reports')
  }
}

// 通用API
export const commonApi = {
  // 健康检查
  async healthCheck() {
    return request.get('/ping')
  }
}

// 默认导出
export default {
  user: userApi,
  questionnaire: questionnaireApi,
  checkin: checkinApi,
  common: commonApi
}