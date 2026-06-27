import type { Agent } from '../types/index.ts'

export const agents: Agent[] = [
  {
    id: 'requirement',
    name: '需求澄清师',
    icon: 'fas fa-clipboard-list',
    primaryColor: '#4f8cf7',
    description: '帮你理清需求，明确目标',
    welcomeMessage: '你好！我是需求澄清师，请告诉我你的项目目标，我来帮你细化需求。 📋'
  },
  {
    id: 'tech',
    name: '技术拆解师',
    icon: 'fas fa-code-branch',
    primaryColor: '#20b2aa',
    description: '技术方案拆解与架构设计',
    welcomeMessage: '技术拆解师在此！我们来分析技术实现路径吧。 🔧'
  },
  {
    id: 'quality',
    name: '质量审查师',
    icon: 'fas fa-check-double',
    primaryColor: '#e67e22',
    description: '质量保障与测试策略',
    welcomeMessage: '质量审查师上线，我们来确保交付质量。 ✅'
  },
  {
    id: 'delivery',
    name: '交付规划师',
    icon: 'fas fa-calendar-check',
    primaryColor: '#9b59b6',
    description: '交付计划与风险管理',
    welcomeMessage: '交付规划师报到！让我们制定可行的交付计划。 📅'
  }
]

export const defaultAgentId = 'requirement'