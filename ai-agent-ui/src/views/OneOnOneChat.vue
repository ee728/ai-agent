<template>
  <div class="app">
    <MainSidebar
      v-model:collapsed="sidebarCollapsed"
      :currentAgentId="currentAgentId"
      :knowledgeMap="knowledgeMap"
      activeMode="chat"
      @select-agent="handleSelectAgent"
      @upload-knowledge="handleUploadKnowledge"
      @new-project="showCreateModal = true"
    />
    <div class="main-content">
      <EmptyStateGuide
        v-if="showHomepage"
        @new-project="showCreateModal = true"
      />
      <ChatArea
        v-else
        :agent="currentAgent"
        :knowledge="knowledgeMap[currentAgentId] || ''"
        @send-message="handleSendMessage"
      />
    </div>
    <ProjectCreateModal
      :visible="showCreateModal"
      @close="showCreateModal = false"
      @created="onProjectCreated"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onUnmounted } from 'vue'
import MainSidebar from '../components/sidebar/MainSidebar.vue'
import ChatArea from '../components/ChatArea.vue'
import ProjectCreateModal from '../components/ui/ProjectCreateModal.vue'
import EmptyStateGuide from '../components/ui/EmptyStateGuide.vue'
import { agents, defaultAgentId } from '../config/agents'
import { streamChat } from '../api/client'
import { useProjectStore } from '../stores/projectStore'
import { useGroupStore } from '../stores/groupStore'

const projectStore = useProjectStore()
const groupStore = useGroupStore()
const currentAgentId = ref(defaultAgentId)
const showCreateModal = ref(false)
const currentAgent = computed(() => agents.find(a => a.id === currentAgentId.value) || agents[0])
const sidebarCollapsed = ref(false)
const knowledgeMap = reactive<Record<string, string>>({})

const showHomepage = ref(true)  // 首次进入总是显示主页

const handleSelectAgent = (id: string) => {
  currentAgentId.value = id
  if (!projectStore.projectId) {
    showCreateModal.value = true
  } else {
    showHomepage.value = false  // 有项目时切换 Agent 进入聊天
  }
}
const handleUploadKnowledge = (agentId: string, content: string) => { knowledgeMap[agentId] = content }

let _abort: (() => void) | null = null

const handleSendMessage = async (message: string, _image?: string) => {
  const agent = currentAgent.value
  if (!projectStore.projectId) {
    // 无项目时提示用户创建
    window.dispatchEvent(new CustomEvent('chat-sse', { detail: {
      eventType: 'token', data: { content: '' }, agent
    }}))
    window.dispatchEvent(new CustomEvent('chat-sse', { detail: {
      eventType: 'agent_end', data: {}, agent
    }}))
    window.dispatchEvent(new CustomEvent('chat-sse', { detail: {
      eventType: 'system', data: { content: '请先点击左上角 + 新建项目，或切换到群聊模式' }, agent
    }}))
    return
  }
  // C2: 注入知识库上下文
  const knowledge = knowledgeMap[agent.id]
  const enrichedMessage = knowledge
    ? `[知识库上下文]\n${knowledge}\n[/知识库上下文]\n\n${message}`
    : message
  try {
    _abort = await streamChat(
      projectStore.projectId, agent.role, enrichedMessage,
      (eventType, data) => {
        window.dispatchEvent(new CustomEvent('chat-sse', { detail: { eventType, data, agent } }))
      },
      (err) => { console.error('SSE error:', err)
        window.dispatchEvent(new CustomEvent('chat-sse', { detail: {
          eventType: 'error', data: { error: '连接后端失败，请确认服务已启动' }, agent
        }}))
      }
    )
  } catch (e) {
    console.error('Failed to start chat:', e)
    window.dispatchEvent(new CustomEvent('chat-sse', { detail: {
      eventType: 'error', data: { error: '启动对话失败: ' + String(e) }, agent
    }}))
  }
}

function onProjectCreated(_projectId: string) {
  showCreateModal.value = false
  showHomepage.value = false
  groupStore.reset()
}

onUnmounted(() => { if (_abort) _abort() })
</script>

<style scoped>
.app { display: flex; height: 100vh; width: 100vw; background: var(--md-sys-color-surface); overflow: hidden; }
.main-content { flex: 1; min-width: 0; background: var(--md-sys-color-surface); }
</style>
