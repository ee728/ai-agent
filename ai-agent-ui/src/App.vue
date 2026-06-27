<template>
  <div class="app">
    <Sidebar
      v-model:collapsed="sidebarCollapsed"
      :currentAgentId="currentAgentId"
      :knowledgeMap="knowledgeMap"
      @select-agent="handleSelectAgent"
      @upload-knowledge="handleUploadKnowledge"
    />
    <div class="main-content">
      <ChatArea
        :agent="currentAgent"
        :knowledge="knowledgeMap[currentAgentId] || ''"
        @send-message="handleSendMessage"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive } from 'vue'
import Sidebar from './components/Sidebar.vue'
import ChatArea from './components/ChatArea.vue'
import { agents, defaultAgentId } from './config/agents'

const currentAgentId = ref(defaultAgentId)
const currentAgent = computed(() => {
  return agents.find(a => a.id === currentAgentId.value) || agents[0]
})

const sidebarCollapsed = ref(false)
const knowledgeMap = reactive<Record<string, string>>({})

const handleSelectAgent = (id: string) => {
  currentAgentId.value = id
}

const handleUploadKnowledge = (agentId: string, content: string) => {
  knowledgeMap[agentId] = content
}

const handleSendMessage = async (message: string, image?: string) => {
  if (image) {
    console.log('📷 图片已收到，长度:', image.length)
  }
  console.log('💬 发送消息:', message, '知识库:', knowledgeMap[currentAgentId.value])
}
</script>

<style scoped>
.app {
  display: flex;
  height: 100vh;
  width: 100vw;
  background: var(--md-sys-color-surface);
  overflow: hidden;
}
.main-content {
  flex: 1;
  min-width: 0;
  background: var(--md-sys-color-surface);
}
</style>