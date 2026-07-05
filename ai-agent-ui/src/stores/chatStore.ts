import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { AgentRole, Message } from '../types'

export const useChatStore = defineStore('chat', () => {
  const currentMode = ref<string>('one-on-one')
  const messages = ref<Message[]>([])
  const isStreaming = ref(false)
  const activeStreamId = ref<string | null>(null)
  const activeAgentRole = ref<AgentRole | null>(null)

  function addMessage(msg: Message) {
    messages.value.push(msg)
  }

  function appendToLastBot(token: string, agentRole?: AgentRole) {
    const last = messages.value[messages.value.length - 1]
    if (last && last.role === 'bot') {
      last.content += token
    } else {
      messages.value.push({
        role: 'bot',
        content: token,
        time: new Date().toLocaleTimeString(),
        agentRole: agentRole,
      })
    }
  }

  function clearMessages() {
    messages.value = []
  }

  function setMode(mode: string) {
    currentMode.value = mode
  }

  return { currentMode, messages, isStreaming, activeStreamId, activeAgentRole,
    addMessage, appendToLastBot, clearMessages, setMode }
})
