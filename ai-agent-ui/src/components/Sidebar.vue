<template>
  <aside class="sidebar" :class="{ collapsed: collapsed }">
    <div class="sidebar-header">
      <button class="toggle-btn" @click="toggleCollapse">
        <i class="fas" :class="collapsed ? 'fa-chevron-right' : 'fa-chevron-left'"></i>
      </button>
      <span v-if="!collapsed" class="brand">AI 智能体</span>
    </div>
    <ul class="agent-list">
      <li
        v-for="agent in agents"
        :key="agent.id"
        class="agent-item"
        :class="{ active: agent.id === currentAgentId }"
      >
        <div class="agent-left" @click="selectAgent(agent.id)">
          <div class="agent-icon" :style="{ background: agent.primaryColor }">
            <i :class="agent.icon"></i>
          </div>
          <span v-if="!collapsed" class="agent-name">{{ agent.name }}</span>
          <span v-if="!collapsed" class="agent-desc">{{ agent.description }}</span>
        </div>
        <div class="agent-actions" v-if="!collapsed">
          <button class="upload-btn" @click.stop="triggerFileUpload(agent.id)" title="上传知识库文件 (.txt)">
            <i class="fas fa-file-alt"></i>
          </button>
          <span v-if="knowledgeMap[agent.id]" class="knowledge-indicator" title="已上传知识库">✅</span>
          <input
            type="file"
            accept=".txt"
            style="display: none"
            :ref="(el) => setInputRef(agent.id, el)"
            @change="handleFileChange(agent.id, $event)"
          />
        </div>
      </li>
    </ul>
  </aside>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { agents } from '../config/agents'

const props = defineProps<{
  currentAgentId: string
  collapsed?: boolean
  knowledgeMap: Record<string, string>
}>()

const emit = defineEmits<{
  (e: 'update:collapsed', value: boolean): void
  (e: 'select-agent', id: string): void
  (e: 'upload-knowledge', agentId: string, content: string): void
}>()

const collapsed = ref(props.collapsed ?? false)
const fileInputRefs = reactive<Record<string, HTMLInputElement | null>>({})

const setInputRef = (id: string, el: any) => {
  if (el instanceof HTMLInputElement) {
    fileInputRefs[id] = el
  }
}

const toggleCollapse = () => {
  collapsed.value = !collapsed.value
  emit('update:collapsed', collapsed.value)
}

const selectAgent = (id: string) => {
  emit('select-agent', id)
  collapsed.value = true
  emit('update:collapsed', true)
}

const triggerFileUpload = (agentId: string) => {
  const input = fileInputRefs[agentId]
  if (input) input.click()
}

const handleFileChange = (agentId: string, event: Event) => {
  const input = event.target as HTMLInputElement
  if (!input.files || input.files.length === 0) return
  const file = input.files[0]
  if (!file.name.endsWith('.txt')) {
    alert('请上传 .txt 格式的文件')
    input.value = ''
    return
  }
  const reader = new FileReader()
  reader.onload = (e) => {
    const content = e.target?.result as string
    emit('upload-knowledge', agentId, content)
    input.value = ''
  }
  reader.readAsText(file, 'UTF-8')
}
</script>

<style scoped>
.sidebar {
  width: 280px;
  height: 100vh;
  background: var(--md-sys-color-surface-container);
  border-right: 1px solid var(--md-sys-color-outline-variant);
  display: flex;
  flex-direction: column;
  transition: width 0.35s cubic-bezier(0.4, 0, 0.2, 1);
  flex-shrink: 0;
  overflow: hidden;
  will-change: width;
}
.sidebar.collapsed {
  width: 64px;
}

.brand {
  font-weight: 500;
  font-size: 18px;
  color: var(--md-sys-color-on-surface);
  white-space: nowrap;
  transition: opacity 0.3s ease, transform 0.3s ease;
  will-change: transform, opacity;
}
.sidebar.collapsed .brand {
  opacity: 0;
  transform: translateX(-10px);
  pointer-events: none;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 16px 16px;
  border-bottom: 1px solid var(--md-sys-color-outline-variant);
  flex-shrink: 0;
}

.toggle-btn {
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 6px;
  border-radius: 50%;
  color: var(--md-sys-color-on-surface-variant);
  transition: background 0.2s, transform 0.2s;
  font-size: 18px;
}
.toggle-btn:hover {
  background: var(--md-sys-color-surface-container-highest);
}

.agent-list {
  flex: 1;
  list-style: none;
  padding: 8px 12px;
  margin: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.agent-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-radius: 14px;
  transition: background 0.15s;
  cursor: default;
  background: transparent;
}
.agent-item:hover {
  background: var(--md-sys-color-surface-container-highest);
}
.agent-item.active {
  background: var(--md-sys-color-secondary-container);
}

/* 折叠状态下，调整内边距为左右居中 */
.sidebar.collapsed .agent-item {
  padding: 8px; /* 左右内边距统一为8px，使得图标居中 */
  justify-content: center; /* 内容居中 */
}

.sidebar.collapsed .agent-left {
  flex: 0 0 auto; /* 不拉伸 */
  justify-content: center;
  gap: 0;
}

.sidebar.collapsed .agent-name,
.sidebar.collapsed .agent-desc,
.sidebar.collapsed .agent-actions {
  display: none; /* 彻底隐藏，不占用空间 */
}

.agent-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  cursor: pointer;
  min-width: 0;
}

.agent-icon {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 18px;
  flex-shrink: 0;
}

.agent-name {
  font-weight: 600;
  font-size: 15px;
  color: var(--md-sys-color-on-surface);
  white-space: nowrap;
  transition: opacity 0.3s ease, transform 0.3s ease;
  will-change: transform, opacity;
  flex-shrink: 0;
}

.agent-desc {
  font-size: 12px;
  color: var(--md-sys-color-on-surface-variant);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  transition: opacity 0.3s ease, transform 0.3s ease;
  will-change: transform, opacity;
  max-width: 100px;
  flex-shrink: 1;
}

.agent-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
  transition: opacity 0.3s ease, transform 0.3s ease, width 0.3s ease;
  will-change: transform, opacity, width;
  overflow: hidden;
  padding-left: 4px;
}
.sidebar.collapsed .agent-actions {
  display: none; /* 确保不显示 */
}

.upload-btn {
  background: transparent;
  border: none;
  color: var(--md-sys-color-on-surface-variant);
  cursor: pointer;
  font-size: 16px;
  padding: 4px 4px;
  border-radius: 6px;
  transition: background 0.2s, color 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
}
.upload-btn:hover {
  background: var(--md-sys-color-surface-container-highest);
  color: var(--md-sys-color-on-surface);
}

.knowledge-indicator {
  font-size: 14px;
  flex-shrink: 0;
}

/* 滚动条 */
.agent-list::-webkit-scrollbar {
  width: 4px;
}
.agent-list::-webkit-scrollbar-thumb {
  background: var(--md-sys-color-outline-variant);
  border-radius: 10px;
}
</style>