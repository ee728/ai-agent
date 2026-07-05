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
            <ThinkBlock :content="msg.content" />
            <div class="message-text" v-if="msg.content && msg.role === 'bot'">
              <MessageRenderer :content="msg.content" />
              <span v-if="isTyping && index === messages.length-1" class="stream-cursor">|</span>
            </div>
            <div class="message-text" v-else-if="msg.content && msg.role !== 'bot'">{{ msg.content }}</div>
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
import { ref, watch, nextTick, onMounted, onUnmounted } from 'vue'
import type { Message, Agent } from '../types'
import MessageInput from './MessageInput.vue'
import ThinkBlock from './chat/ThinkBlock.vue'
import MessageRenderer from './chat/MessageRenderer.vue'

const props = defineProps<{
  agent: Agent
  knowledge?: string
}>()

const emit = defineEmits<{
  (e: 'send-message', text: string, image?: string): void
}>()

// 从 localStorage 加载历史消息
function loadMessages(agentId: string): Message[] {
  try {
    const raw = localStorage.getItem(`qunce_chat_${agentId}`)
    if (raw) return JSON.parse(raw)
  } catch { /* ignore */ }
  return [{
    role: 'bot',
    content: props.agent.welcomeMessage,
    time: new Date().toLocaleTimeString(),
    agentIcon: props.agent.icon,
    agentColor: props.agent.primaryColor,
  }]
}

function saveMessages(agentId: string, msgs: Message[]) {
  try {
    const toSave = msgs.slice(-50) // 只保留最近50条
    localStorage.setItem(`qunce_chat_${agentId}`, JSON.stringify(toSave))
  } catch { /* ignore */ }
}

const messages = ref<Message[]>(loadMessages(props.agent.id))

// 自动保存
watch(messages, (val) => saveMessages(props.agent.id, val), { deep: true })

const isTyping = ref(false)
const streamingContent = ref('')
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
}

const sendImage = (imageBase64: string) => {
  emit('send-message', '📷 图片', imageBase64)
  addUserMessage('📷 图片', imageBase64)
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

// SSE 集成：父组件通过 window events 驱动流式写入
function handleSseEvent(e: CustomEvent) {
  const { eventType, data, agent } = e.detail
  switch (eventType) {
    case 'agent_start':
      isTyping.value = true
      streamingContent.value = ''
      if (!messages.value.length || messages.value[messages.value.length - 1].role !== 'bot' || messages.value[messages.value.length - 1].agentIcon !== agent.icon) {
        messages.value.push({
          role: 'bot',
          content: '',
          time: new Date().toLocaleTimeString(),
          agentIcon: agent.icon,
          agentColor: agent.primaryColor,
          agentRole: agent.role,
        })
      }
      break
    case 'token':
      streamingContent.value += (data.content || '')
      { const last = messages.value[messages.value.length - 1]
      if (last && last.role === 'bot') last.content = streamingContent.value }
      scrollToBottom()
      break
    case 'agent_end':
      isTyping.value = false
      streamingContent.value = ''
      break
    case 'conclusion':
      break
    case 'error':
      isTyping.value = false
      messages.value.push({ role: 'system', content: '❌ ' + (data.error || '请求失败'), time: new Date().toLocaleTimeString() })
      break
  }
}

onMounted(() => { window.addEventListener('chat-sse', handleSseEvent as EventListener) })
onUnmounted(() => { window.removeEventListener('chat-sse', handleSseEvent as EventListener) })

function stripThink(content: string): string {
  return content.replace(/<!--think-->[\s\S]*?<!--\/think-->/g, '')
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
  streamingContent.value = ''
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
  background: var(--md-sys-color-surface-container);
  padding: 14px 18px;
  border-radius: var(--coze-radius-xl, 16px) var(--coze-radius-xl, 16px) var(--coze-radius-xl, 16px) var(--coze-radius-sm, 6px);
  font-size: 14px; line-height: 1.6;
  color: var(--md-sys-color-on-surface);
  max-width: 85%; border: none;
  word-break: break-word;
  box-shadow: var(--coze-shadow-sm, 0 1px 2px rgba(0,0,0,.04));
  transition: transform 0.2s ease, box-shadow 0.2s ease;
  cursor: default;
}
.message-content:hover {
  transform: translateY(-1px);
  box-shadow: var(--coze-shadow-md, 0 2px 8px rgba(0,0,0,.06));
}
.message.user .message-content {
  background: linear-gradient(135deg, #eef2ff, #e0e7ff);
  color: #1e1b4b;
  border-radius: var(--coze-radius-xl, 16px) var(--coze-radius-xl, 16px) var(--coze-radius-sm, 6px) var(--coze-radius-xl, 16px);
  margin-left: auto;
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
.stream-cursor { animation: blink 1s step-end infinite; color: var(--md-sys-color-primary); font-weight: 700; }
@keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }
.message-list-container::-webkit-scrollbar {
  width: 4px;
}
.message-list-container::-webkit-scrollbar-thumb {
  background: var(--md-sys-color-outline-variant);
  border-radius: 10px;
}
</style>