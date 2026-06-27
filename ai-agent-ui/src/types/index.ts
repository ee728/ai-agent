// src/types/index.ts
export interface Message {
  role: 'user' | 'bot'
  content: string
  time: string
  image?: string
  agentIcon?: string
  agentColor?: string
  agentName?: string   // 新增：智能体名字
}

export interface Agent {
  id: string
  name: string
  icon: string
  primaryColor: string
  description: string
  welcomeMessage: string
}

export interface AgentConfig {
  currentAgentId: string
}