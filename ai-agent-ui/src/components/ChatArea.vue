<template>
  <div class="chat-area">
    <header class="chat-header">
      <div class="agent-info">
        <div class="agent-icon" :style="{ background: props.agent.primaryColor }">
          <i :class="props.agent.icon"></i>
        </div>
        <div>
          <h2>{{ props.agent.name }}</h2>
          <span class="status-badge">
            <i class="fas fa-circle"></i> 在线
          </span>
        </div>
      </div>
      <button class="clear-btn" @click="clearChat" title="清空对话">
        <i class="fas fa-eraser"></i>
      </button>
    </header>

    <div class="message-list-container" ref="messageListRef">
      <div class="message-list">
        <div
          v-for="(msg, index) in messages"
          :key="index"
          class="message"
          :class="[msg.role, { 'slide-in': true }]"
          :style="{ animationDelay: (index * 0.05) + 's' }"
        >
          <div 
            class="message-avatar" 
            :class="msg.role"
            :style="msg.role === 'bot' ? { background: msg.agentColor || '#6750A4' } : {}"
          >
            <i :class="msg.role === 'bot' ? msg.agentIcon || 'fas fa-robot' : 'fas fa-user'"></i>
          </div>
          <div class="message-content" :class="msg.role">
            <div class="message-text" v-if="msg.content">{{ msg.content }}</div>
            <div class="message-image" v-if="msg.image">
              <img :src="msg.image" alt="上传的图片" />
            </div>
            <div class="message-time">
              <i class="far fa-clock"></i> {{ msg.time }}
              <i class="fas fa-check-double" v-if="msg.role === 'bot'"></i>
            </div>
          </div>
        </div>
        <div v-if="isTyping" class="message bot slide-in" style="animation-delay: 0s;">
          <div class="message-avatar bot" :style="{ background: props.agent.primaryColor }">
            <i :class="props.agent.icon"></i>
          </div>
          <div class="message-content bot">
            <div class="typing-indicator">
              <span></span><span></span><span></span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <MessageInput
      :placeholder="`和 ${props.agent.name} 说点什么...`"
      :primaryColor="props.agent.primaryColor"
      @send-text="sendText"
      @send-image="sendImage"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import type { Message, Agent } from '../types'
import MessageInput from './MessageInput.vue'

const props = defineProps<{
  agent: Agent
  knowledge?: string
}>()

const emit = defineEmits<{
  (e: 'send-message', text: string, image?: string): void
}>()

const messages = ref<Message[]>([
  {
    role: 'bot',
    content: props.agent.welcomeMessage,
    time: new Date().toLocaleTimeString(),
    agentIcon: props.agent.icon,
    agentColor: props.agent.primaryColor,
  }
])

const isTyping = ref(false)
const messageListRef = ref<HTMLElement | null>(null)

watch(() => props.agent, (newAgent) => {
  const last = messages.value[messages.value.length - 1]
  if (!last || last.content !== newAgent.welcomeMessage || last.role !== 'bot' || last.agentIcon !== newAgent.icon) {
    messages.value.push({
      role: 'bot',
      content: newAgent.welcomeMessage,
      time: new Date().toLocaleTimeString(),
      agentIcon: newAgent.icon,
      agentColor: newAgent.primaryColor,
    })
    scrollToBottom()
  }
}, { immediate: false })

const scrollToBottom = async () => {
  await nextTick()
  if (messageListRef.value) {
    messageListRef.value.scrollTop = messageListRef.value.scrollHeight
  }
}

const sendText = (text: string) => {
  emit('send-message', text)
  addUserMessage(text)
  simulateReply()
}

const sendImage = (imageBase64: string) => {
  emit('send-message', '📷 图片', imageBase64)
  addUserMessage('📷 图片', imageBase64)
  simulateReply('收到一张图片，让我看看... 👀')
}

const addUserMessage = (content: string, image?: string) => {
  messages.value.push({
    role: 'user',
    content,
    time: new Date().toLocaleTimeString(),
    image
  })
  scrollToBottom()
}

const simulateReply = (customReply?: string) => {
  isTyping.value = true
  scrollToBottom()
  setTimeout(() => {
    let reply = customReply || generateReplyByAgent(props.agent)
    messages.value.push({
      role: 'bot',
      content: reply,
      time: new Date().toLocaleTimeString(),
      agentIcon: props.agent.icon,
      agentColor: props.agent.primaryColor,
    })
    isTyping.value = false
    scrollToBottom()
  }, 800 + Math.random() * 600)
}

const generateReplyByAgent = (agent: Agent): string => {
  const userInput = messages.value.filter(m => m.role === 'user').pop()?.content || ''
  const lower = userInput.toLowerCase()
  switch (agent.id) {
    case 'requirement':
      if (lower.includes('项目') || lower.includes('目标')) return '好的，我们来梳理一下项目目标。请告诉我主要功能点？'
      if (lower.includes('用户') || lower.includes('角色')) return '用户角色分析很关键，能详细描述一下用户画像吗？'
      return '需求澄清中… 能提供更多背景信息吗？'
    case 'tech':
      if (lower.includes('架构') || lower.includes('技术')) return '我们可以采用微服务架构，前端用Vue，后端用Node.js。'
      if (lower.includes('数据库') || lower.includes('存储')) return '建议使用PostgreSQL，支持复杂查询。'
      return '技术方案正在拆解，请稍候。'
    case 'quality':
      if (lower.includes('测试') || lower.includes('bug')) return '测试策略应包括单元测试、集成测试和端到端测试。'
      if (lower.includes('质量') || lower.includes('标准')) return '我们将制定质量度量标准，包括代码覆盖率和缺陷密度。'
      return '质量审查进行中，确保每个环节都有检验。'
    case 'delivery':
      if (lower.includes('时间') || lower.includes('进度')) return '根据当前需求，我们建议分阶段交付，首个里程碑在两周后。'
      if (lower.includes('风险') || lower.includes('问题')) return '风险识别和应对计划已启动，我们会定期回顾。'
      return '交付规划中，请确认关键里程碑。'
    default:
      return '收到，我会尽快回复。'
  }
}

const clearChat = () => {
  messages.value = [
    {
      role: 'bot',
      content: '对话已重置，有什么新问题吗？ 🤖',
      time: new Date().toLocaleTimeString(),
      agentIcon: props.agent.icon,
      agentColor: props.agent.primaryColor,
    }
  ]
  scrollToBottom()
}
</script>

<style scoped>
/* 保留原始尺寸：内边距、头像大小、气泡内边距、字体大小等完全不变 */
.chat-area {
  display: flex;
  flex-direction: column;
  height: 100vh;
  padding: 20px 24px 20px 24px;
  background: var(--md-sys-color-surface);
  flex: 1;
  min-width: 0;
}
.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--md-sys-color-outline-variant);
  flex-shrink: 0;
}
.agent-info {
  display: flex;
  align-items: center;
  gap: 14px;
}
.agent-icon {
  width: 48px;
  height: 48px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 22px;
  flex-shrink: 0;
  box-shadow: var(--md-sys-elevation-1);
}
.agent-info h2 {
  font-size: 20px;
  font-weight: 700;
  margin: 0;
  color: var(--md-sys-color-on-surface);
}
.status-badge {
  background: var(--md-sys-color-secondary-container);
  color: var(--md-sys-color-on-secondary-container);
  font-size: 11px;
  font-weight: 600;
  padding: 4px 14px;
  border-radius: 40px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: 1px solid var(--md-sys-color-outline-variant);
}
.status-badge i {
  font-size: 8px;
  color: #19a34a;
}
.clear-btn {
  background: transparent;
  border: none;
  font-size: 18px;
  color: var(--md-sys-color-on-surface-variant);
  cursor: pointer;
  padding: 8px;
  border-radius: 50%;
  transition: background 0.2s;
}
.clear-btn:hover {
  background: var(--md-sys-color-surface-container-highest);
  color: var(--md-sys-color-on-surface);
}

.message-list-container {
  flex: 1;
  overflow-y: auto;
  padding: 16px 0;
  margin-bottom: 12px;
}
.message-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.message {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  opacity: 0;
  transform: translateY(12px) scale(0.98);
  animation: slideIn 0.35s ease forwards;
}
@keyframes slideIn {
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}
.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--md-sys-color-surface-container-highest);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--md-sys-color-on-surface-variant);
  font-size: 16px;
  flex-shrink: 0;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
  cursor: default;
}
.message-avatar:hover {
  transform: translateY(-2px);
  box-shadow: var(--md-sys-elevation-2);
}
.message-avatar.bot {
  color: white;
  box-shadow: var(--md-sys-elevation-1);
}
.message-content {
  background: var(--md-sys-color-surface-container-highest);
  padding: 12px 16px;
  border-radius: 20px 20px 20px 6px;
  font-size: 15px;
  line-height: 1.5;
  color: var(--md-sys-color-on-surface);
  max-width: 85%;
  border: 1px solid var(--md-sys-color-outline-variant);
  word-break: break-word;
  box-shadow: var(--md-sys-elevation-1);
  transition: transform 0.2s ease, box-shadow 0.2s ease, background 0.2s ease;
  cursor: default;
}
.message-content:hover {
  transform: translateY(-2px);
  box-shadow: var(--md-sys-elevation-2);
}
.message.user .message-content {
  background: var(--md-sys-color-primary-container);
  color: var(--md-sys-color-on-primary-container);
  border-radius: 20px 20px 6px 20px;
  margin-left: auto;
  border-color: var(--md-sys-color-primary-container);
}
.message.user {
  flex-direction: row-reverse;
}
.message.user .message-avatar {
  background: var(--md-sys-color-primary-container);
  color: var(--md-sys-color-on-primary-container);
}
.message-text {
  margin-bottom: 4px;
}
.message-image img {
  max-width: 100%;
  max-height: 260px;
  border-radius: 16px;
  box-shadow: var(--md-sys-elevation-1);
  display: block;
  margin: 6px 0 4px;
}
.message-time {
  font-size: 11px;
  color: var(--md-sys-color-on-surface-variant);
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 4px;
}
.message-time i {
  font-size: 11px;
  color: var(--md-sys-color-on-surface-variant);
}
.message-time .fa-check-double {
  color: var(--md-sys-color-primary);
}

.typing-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 0;
}
.typing-indicator span {
  width: 8px;
  height: 8px;
  background: var(--md-sys-color-on-surface-variant);
  border-radius: 50%;
  display: inline-block;
  animation: typingBounce 1.4s infinite both;
}
.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }
@keyframes typingBounce {
  0%, 60%, 100% { transform: translateY(0); opacity: 0.3; }
  30% { transform: translateY(-6px); opacity: 1; }
}
.message-list-container::-webkit-scrollbar {
  width: 4px;
}
.message-list-container::-webkit-scrollbar-thumb {
  background: var(--md-sys-color-outline-variant);
  border-radius: 10px;
}
</style>