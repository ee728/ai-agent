export interface Message {
  role: 'user' | 'bot'
  content: string
  time: string
  image?: string   // 新增：图片的 base64 或 URL
}

export interface AgentConfig {
  name: string
  avatarIcon: string
  primaryColor: string
  status: string
  model: string
  speed: string
  placeholder: string
  apiEndpoint?: string
  welcomeMessage?: string
}