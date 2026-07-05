import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { AgentRole } from '../types'
import { agents as agentConfigs } from '../config/agents'

export const useAgentStore = defineStore('agent', () => {
  const agents = ref(agentConfigs)
  const selectedAgent = ref<AgentRole | null>(null)

  const getAgent = (role: AgentRole) => agents.value.find(a => a.role === role)

  const updateStatus = (role: AgentRole, status: string) => {
    const agent = agents.value.find(a => a.role === role)
    if (agent) agent.description = status
  }

  return { agents, selectedAgent, getAgent, updateStatus }
})
