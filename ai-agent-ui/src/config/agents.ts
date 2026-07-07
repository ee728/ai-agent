import type { Agent } from '../types/index'

export const agents: Agent[] = [
  {
    id: 'clarifier',
    role: 'clarifier',
    name: '需求澄清师',
    shortName: '澄清师',
    icon: 'fas fa-clipboard-list',
    primaryColor: '#4A90D9',
    description: '帮你理清需求，明确目标',
    welcomeMessage: '你好！我是需求澄清师，请告诉我你的项目目标，我来帮你细化需求。',
    model: 'DeepSeek-Chat',
    personality: '资深BA分析师，10年需求分析经验，擅长识别模糊表述和信息缺口',
    placeholder: '粘贴原始需求，我会帮你分析...',
    stanceKind: 'constructive',
  },
  {
    id: 'decomposer',
    role: 'decomposer',
    name: '技术拆解师',
    shortName: '拆解师',
    icon: 'fas fa-code-branch',
    primaryColor: '#27AE60',
    description: '技术方案拆解与架构设计',
    welcomeMessage: '技术拆解师在此！我们来分析技术实现路径吧。',
    model: 'DeepSeek-Chat',
    personality: '全栈技术架构师，擅长任务拆解和工时评估',
    placeholder: '输入需求描述，我来拆解技术方案...',
    stanceKind: 'constructive',
  },
  {
    id: 'reviewer',
    role: 'reviewer',
    name: '质量审查师',
    shortName: '审查师',
    icon: 'fas fa-check-double',
    primaryColor: '#E67E22',
    description: '质量保障与测试策略',
    welcomeMessage: '质量审查师上线，我们来确保交付质量。',
    model: 'DeepSeek-Chat',
    personality: '资深QA测试专家，思维缜密，专门挑刺，不轻易放行',
    placeholder: '输入需要审查的结论，我来找问题...',
    stanceKind: 'adversarial',
  },
  {
    id: 'planner',
    role: 'planner',
    name: '交付规划师',
    shortName: '规划师',
    icon: 'fas fa-calendar-check',
    primaryColor: '#059669',
    description: '交付计划与风险管理',
    welcomeMessage: '交付规划师报到！让我们制定可行的交付计划。',
    model: 'DeepSeek-Chat',
    personality: '技术PM，擅长整合多方观点，输出标准化、可执行的交付包',
    placeholder: '讨论结果已汇总，我来生成最终交付包...',
    stanceKind: 'synthesis',
  },
]

export const defaultAgentId = 'clarifier'

// Soft backgrounds derived from primaryColor (5% alpha) for hover/active states
export const agentSoftColors: Record<string, string> = {
  clarifier: 'rgba(74, 144, 217, 0.08)',
  decomposer: 'rgba(39, 174, 96, 0.08)',
  reviewer: 'rgba(230, 126, 34, 0.08)',
  planner: 'rgba(5, 150, 105, 0.08)',
}