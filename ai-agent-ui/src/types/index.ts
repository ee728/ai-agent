// ===== Agent 类型 =====
export type AgentRole = 'clarifier' | 'decomposer' | 'reviewer' | 'planner'
export type StanceKind = 'constructive' | 'adversarial' | 'synthesis'

export interface Agent {
  // 同事的原有字段（UI 展示）
  id: string
  name: string
  icon: string
  primaryColor: string
  description: string
  welcomeMessage: string
  // st_ai 扩展字段（后端交互）
  role: AgentRole
  shortName: string
  model: string
  personality: string
  placeholder: string
  stanceKind: StanceKind
}

// ===== 消息 =====
export interface Message {
  role: 'user' | 'bot' | 'system'
  content: string
  time: string
  image?: string
  agentIcon?: string
  agentColor?: string
  agentName?: string
  agentRole?: AgentRole
  messageType?: 'chat' | 'conclusion' | 'correction' | 'system'
  conclusionId?: string
  roundNumber?: number
}

// ===== 项目 & 结论 =====
export interface Conclusion {
  id: string
  content: string
  source_agent: AgentRole
  source_mode: 'one-on-one' | 'group' | 'human'
  confirmed_at?: string
  category: 'functional' | 'technical' | 'quality' | 'planning'
  immutable?: boolean
}

export interface ProjectContext {
  project_id: string
  name: string
  domain: string
  original_requirement: string
  public_conclusions: Conclusion[]
  round_summaries: any[]
  corrections: Correction[]
  project_memory: string
  created_at: string
  updated_at: string
}

export interface Correction {
  id: string
  target_conclusion_id?: string
  target_round_number?: number
  content: string
  scope: 'specific' | 'broad'
  applied_at?: string
}

// ===== 群聊状态 =====
export interface GroupChatState {
  currentRound: number
  speakingOrder: AgentRole[]
  currentSpeakerIndex: number
  isRunning: boolean
  roundOutcomes: RoundOutcome[]
}

export interface RoundOutcome {
  round: number
  agent: AgentRole
  summary: string
  adversarialFindings?: AdversarialFinding[]
}

export interface AdversarialFinding {
  id: string
  target: string
  severity: 'critical' | 'major' | 'minor'
  finding: string
  suggestion: string
  status: 'open' | 'resolved' | 'dismissed'
}

// ===== SSE 事件 =====
export interface SSEEvent {
  type: 'token' | 'conclusion' | 'round_end' | 'discussion_complete'
      | 'agent_start' | 'agent_end' | 'adversarial_finding' | 'system' | 'error'
  agent_role?: AgentRole
  content?: string
  conclusion?: Conclusion
  adversarial_finding?: AdversarialFinding
  round_number?: number
  discussion_complete?: boolean
  final_summary?: string
  error?: string
}
