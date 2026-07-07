<template>
  <aside class="sidebar" :class="{ collapsed: collapsed }">
    <div class="sidebar-header">
      <button class="toggle-btn" @click="toggleCollapse">
        <i class="fas" :class="collapsed ? 'fa-chevron-right' : 'fa-chevron-left'"></i>
      </button>
      <span v-if="!collapsed" class="brand">群策</span>
      <button v-if="!collapsed" class="new-project-btn" @click="$emit('new-project')" title="新建项目">
        <i class="fas fa-plus"></i>
      </button>
    </div>

    <!-- 模式切换 -->
    <div v-if="!collapsed" class="mode-tabs">
      <button :class="['mode-tab', { active: activeMode === 'chat' }]" @click="switchMode('chat')">
        <i class="fas fa-comment"></i> 1v1 私聊
      </button>
      <button :class="['mode-tab', { active: activeMode === 'group' }]" @click="switchMode('group')">
        <i class="fas fa-users"></i> 群聊
        <span v-if="groupRunning" class="group-dot"></span>
      </button>
      <button :class="['mode-tab', { active: activeMode === 'results' }]" @click="switchMode('results')">
        <i class="fas fa-chart-bar"></i> 结果
      </button>
    </div>

    <!-- 项目切换 -->
    <div v-if="activeMode === 'chat' && !collapsed && projectList.length > 0" class="project-switcher">
      <select class="ps-select" :value="currentProjectId" @change="switchProject(($event.target as HTMLSelectElement).value)">
        <option v-for="p in projectList" :key="p.project_id" :value="p.project_id">{{ p.name }}</option>
      </select>
      <button class="ps-new-btn" @click="$emit('new-project')" title="新建项目">+</button>
    </div>

    <!-- 1v1 模式：Agent 列表 -->
    <ul v-if="activeMode === 'chat'" class="agent-list">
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
          <input type="file" accept=".txt" style="display: none"
            :ref="(el) => setInputRef(agent.id, el)"
            @change="handleFileChange(agent.id, $event)" />
        </div>
      </li>
    </ul>

    <!-- 群聊模式：阶段进度 + Agent 状态 -->
    <div v-if="activeMode === 'group' && !collapsed" class="group-panel">
      <div class="gp-section">
        <h4><i class="fas fa-project-diagram"></i> 工作阶段</h4>
        <div class="phase-list">
          <div v-for="(p,i) in groupPhases" :key="p.role"
            :class="['phase-item', { active: p.active, done: p.done }]"
            :style="{ '--c': p.color }">
            <div class="phase-dot"><i :class="p.done ? 'fas fa-check' : ''"></i></div>
            <div class="phase-info">
              <span class="phase-name">{{ p.label }}</span>
              <span class="phase-agent">{{ p.agentName }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="gp-section">
        <h4><i class="fas fa-robot"></i> Agent 状态</h4>
        <div v-for="role in allAgentRoles" :key="role"
          :class="['agent-status-row', { speaking: currentSpeaker === role }]"
          :style="{ '--c': getAgentColor(role) }">
          <div class="asr-dot"></div>
          <span class="asr-name">{{ getAgentName(role) }}</span>
          <span class="asr-state">{{ currentSpeaker === role ? '💬' : timelineItems.some(t => t.agent === role) ? '✓' : '' }}</span>
        </div>
      </div>

      <div class="gp-section" v-if="stats">
        <h4><i class="fas fa-chart-pie"></i> 统计</h4>
        <div class="mini-stats">
          <div class="ms-item" style="--c:#4A90D9"><span class="ms-num">{{ stats.functional }}</span><span class="ms-lbl">功能</span></div>
          <div class="ms-item" style="--c:#27AE60"><span class="ms-num">{{ stats.technical }}</span><span class="ms-lbl">任务</span></div>
          <div class="ms-item" style="--c:#E67E22"><span class="ms-num">{{ stats.quality }}</span><span class="ms-lbl">审查</span></div>
          <div class="ms-item" style="--c:#8E44AD"><span class="ms-num">{{ stats.planning }}</span><span class="ms-lbl">规划</span></div>
        </div>
      </div>

      <div class="gp-section" v-if="groupComplete">
        <button class="btn-view-results" @click="switchMode('results')">
          <i class="fas fa-clipboard-check"></i> 查看交付包
        </button>
      </div>
    </div>

    <!-- 结果模式 -->
    <div v-if="activeMode === 'results' && !collapsed" class="gp-section" style="padding:12px">
      <p style="font-size:12px;color:var(--md-sys-color-on-surface-variant);margin-bottom:8px">
        <i class="fas fa-info-circle"></i> 讨论完成后可查看和导出交付包
      </p>
    </div>

    <button class="settings-btn" @click="window.dispatchEvent(new CustomEvent('qunce:open-settings'))" title="LLM 设置">
      <i class="fas fa-gear"></i>
      <span v-if="!collapsed">设置</span>
    </button>
  </aside>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from 'vue'
import { useRouter } from 'vue-router'
import { agents } from '../../config/agents'
import type { AgentRole } from '../../types'
import { useAgentStore } from '../../stores/agentStore'
import { useProjectStore } from '../../stores/projectStore'

const router = useRouter()
const agentStore = useAgentStore()
const projectStore = useProjectStore()
const allAgentRoles: AgentRole[] = ['clarifier', 'decomposer', 'reviewer', 'planner']
const projectList = computed(() => projectStore.projectList)
const currentProjectId = computed(() => projectStore.currentProjectId)

function switchProject(pid: string) {
  projectStore.switchProject(pid)
  // 通知父组件刷新（由各页面自行处理状态清理）
  window.dispatchEvent(new CustomEvent('project-switched', { detail: { projectId: pid } }))
}

const props = defineProps<{
  currentAgentId: string
  collapsed?: boolean
  knowledgeMap: Record<string, string>
  activeMode?: string
  groupPhases?: { role: string; label: string; agentName: string; color: string; active: boolean; done: boolean }[]
  currentSpeaker?: AgentRole | null
  timelineItems?: { agent: AgentRole; round: number }[]
  stats?: { functional: number; technical: number; quality: number; planning: number }
  groupRunning?: boolean
  groupComplete?: boolean
}>()

const emit = defineEmits<{
  (e: 'update:collapsed', value: boolean): void
  (e: 'update:activeMode', value: string): void
  (e: 'select-agent', id: string): void
  (e: 'upload-knowledge', agentId: string, content: string): void
  (e: 'new-project'): void
  (e: 'open-settings'): void
}>()

const collapsed = ref(props.collapsed ?? false)  // 从父组件读取初始状态
const activeMode = ref(props.activeMode ?? 'chat')
const fileInputRefs = reactive<Record<string, HTMLInputElement | null>>({})

const setInputRef = (id: string, el: any) => { if (el instanceof HTMLInputElement) fileInputRefs[id] = el }

const toggleCollapse = () => {
  collapsed.value = !collapsed.value
  emit('update:collapsed', collapsed.value)
}

const switchMode = (mode: string) => {
  activeMode.value = mode
  emit('update:activeMode', mode)
  if (mode === 'chat') router.push('/chat')
  else if (mode === 'group') router.push('/group')
  else if (mode === 'results') router.push('/results')
}

const selectAgent = (id: string) => {
  emit('select-agent', id)
  // 不再自动折叠，仅当点击折叠按钮时才折叠
}

const triggerFileUpload = (agentId: string) => {
  const input = fileInputRefs[agentId]
  if (input) input.click()
}

const handleFileChange = (agentId: string, event: Event) => {
  const input = event.target as HTMLInputElement
  if (!input.files || input.files.length === 0) return
  const file = input.files[0]
  if (!file.name.endsWith('.txt')) { alert('请上传 .txt 格式的文件'); input.value = ''; return }
  const reader = new FileReader()
  reader.onload = (e) => {
    const content = e.target?.result as string
    emit('upload-knowledge', agentId, content)
    input.value = ''
  }
  reader.readAsText(file, 'UTF-8')
}

function getAgentColor(r?: AgentRole) { return agentStore.getAgent(r!)?.primaryColor || '#999' }
function getAgentName(r?: AgentRole) { return agentStore.getAgent(r!)?.name || 'Agent' }
</script>

<style scoped>
.sidebar {
  width: 260px; height: 100vh;
  background: var(--md-sys-color-surface-container);
  border-right: 1px solid var(--md-sys-color-outline-variant);
  display: flex; flex-direction: column;
  transition: width 0.35s cubic-bezier(0.4, 0, 0.2, 1);
  flex-shrink: 0; overflow: hidden;
}
.sidebar.collapsed { width: 64px; }

.sidebar-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 20px 16px 16px;
  border-bottom: 1px solid var(--md-sys-color-outline-variant); flex-shrink: 0;
}
.brand { font-weight: 500; font-size: 18px; color: var(--md-sys-color-on-surface); white-space: nowrap; }
.toggle-btn {
  background: transparent; border: none; cursor: pointer; padding: 6px; border-radius: 50%;
  color: var(--md-sys-color-on-surface-variant); font-size: 18px;
}
.toggle-btn:hover { background: var(--md-sys-color-surface-container-highest); }
.new-project-btn {
  background: var(--brand-gradient, linear-gradient(135deg, #6366f1, #8b5cf6));
  color: #fff; border: none; cursor: pointer;
  padding: 5px 10px; border-radius: var(--coze-radius-md, 8px); font-size: 12px;
  transition: var(--coze-transition, 0.2s ease);
  box-shadow: var(--coze-shadow-sm, 0 1px 2px rgba(0,0,0,.04));
}
.new-project-btn:hover { transform: translateY(-1px); box-shadow: var(--coze-shadow-md, 0 2px 8px rgba(0,0,0,.06)); }

/* 项目切换 */
.project-switcher {
  display: flex; gap: 4px; padding: 8px 12px;
  border-bottom: 1px solid var(--md-sys-color-outline-variant);
}
.ps-select {
  flex: 1; padding: 6px 8px; border-radius: 8px;
  border: 1px solid var(--md-sys-color-outline-variant);
  background: var(--md-sys-color-surface); font-size: 12px;
  color: var(--md-sys-color-on-surface); cursor: pointer;
  min-width: 0;
}
.ps-new-btn {
  width: 28px; height: 28px; border: none; border-radius: 8px;
  background: var(--brand-gradient); color: #fff;
  font-size: 16px; cursor: pointer; flex-shrink: 0;
}

/* 模式 Tab */
.mode-tabs {
  display: flex; padding: 8px; gap: 4px; border-bottom: 1px solid var(--md-sys-color-outline-variant);
  flex-shrink: 0;
}
.mode-tab {
  flex: 1; padding: 6px 4px; border: none; border-radius: 8px;
  background: transparent; cursor: pointer; font-size: 11px; font-weight: 500;
  color: var(--md-sys-color-on-surface-variant);
  display: flex; align-items: center; justify-content: center; gap: 4px;
  transition: all 0.2s;
}
.mode-tab:hover { background: var(--md-sys-color-surface-container-highest); }
.mode-tab.active { background: var(--md-sys-color-secondary-container); color: var(--md-sys-color-on-secondary-container); }
.group-dot { width: 6px; height: 6px; border-radius: 50%; background: #22c55e; animation: pulseGlow 1.5s infinite; }

/* Agent 列表 */
.agent-list {
  flex: 1; list-style: none; padding: 8px 12px; margin: 0;
  overflow-y: auto; display: flex; flex-direction: column; gap: 4px;
}
.agent-item {
  display: flex; align-items: center; justify-content: space-between;
  padding: 8px 12px; border-radius: 14px; transition: background 0.15s;
  cursor: default; background: transparent;
}
.agent-item:hover { background: var(--md-sys-color-surface-container-highest); }
.agent-item.active { background: var(--md-sys-color-secondary-container); }
.agent-left { display: flex; align-items: center; gap: 12px; flex: 1; cursor: pointer; min-width: 0; }
.agent-icon {
  width: 40px; height: 40px; border-radius: 12px;
  display: flex; align-items: center; justify-content: center;
  color: white; font-size: 18px; flex-shrink: 0;
}
.agent-name { font-weight: 600; font-size: 15px; color: var(--md-sys-color-on-surface); white-space: nowrap; }
.agent-desc {
  font-size: 12px; color: var(--md-sys-color-on-surface-variant);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100px;
}
.agent-actions { display: flex; align-items: center; gap: 6px; }
.upload-btn {
  background: transparent; border: none; color: var(--md-sys-color-on-surface-variant);
  cursor: pointer; font-size: 16px; padding: 4px; border-radius: 6px;
}
.upload-btn:hover { background: var(--md-sys-color-surface-container-highest); color: var(--md-sys-color-on-surface); }
.knowledge-indicator { font-size: 14px; }

/* 群聊面板 */
.group-panel { flex: 1; overflow-y: auto; }
.gp-section { padding: 12px; border-bottom: 1px solid var(--md-sys-color-outline-variant); }
.gp-section h4 { font-size: 12px; color: var(--md-sys-color-on-surface-variant); margin-bottom: 8px; display: flex; align-items: center; gap: 6px; }

.phase-list { display: flex; flex-direction: column; gap: 2px; }
.phase-item { display: flex; align-items: center; gap: 8px; padding: 4px 0; font-size: 11px; }
.phase-dot {
  width: 20px; height: 20px; border-radius: 50%; border: 2px solid var(--md-sys-color-outline-variant);
  display: flex; align-items: center; justify-content: center; font-size: 9px; color: #fff;
  flex-shrink: 0; transition: all 0.3s;
}
.phase-item.done .phase-dot { background: var(--c); border-color: var(--c); }
.phase-item.active .phase-dot { border-color: var(--c); animation: pulseRing 1.5s infinite; }
.phase-info { display: flex; flex-direction: column; }
.phase-name { font-weight: 500; color: var(--md-sys-color-on-surface); }
.phase-agent { font-size: 10px; color: var(--md-sys-color-on-surface-variant); }

.agent-status-row { display: flex; align-items: center; gap: 6px; padding: 4px 0; font-size: 11px; }
.asr-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--md-sys-color-outline-variant); }
.agent-status-row.speaking .asr-dot { background: var(--c); animation: pulseGlow 1s infinite; }
.asr-name { flex: 1; }
.asr-state { font-size: 11px; }

.mini-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; }
.ms-item { text-align: center; padding: 6px; background: var(--md-sys-color-surface-container-highest); border-radius: 8px; }
.ms-num { font-size: 16px; font-weight: 700; color: var(--c); display: block; }
.ms-lbl { font-size: 9px; color: var(--md-sys-color-on-surface-variant); }

.btn-view-results {
  width: 100%; padding: 10px; border: none; border-radius: var(--coze-radius-lg, 12px);
  cursor: pointer; font-size: 12px; font-weight: 600;
  background: var(--brand-gradient, linear-gradient(135deg, #6366f1, #8b5cf6));
  color: #fff; transition: var(--coze-transition, 0.2s ease);
  box-shadow: var(--coze-shadow-sm, 0 1px 2px rgba(0,0,0,.04));
}
.btn-view-results:hover { transform: translateY(-1px); box-shadow: var(--coze-shadow-md, 0 2px 8px rgba(0,0,0,.06)); }

.sidebar.collapsed .mode-tabs,
.sidebar.collapsed .group-panel,
.sidebar.collapsed .agent-desc,
.sidebar.collapsed .agent-actions,
.sidebar.collapsed .agent-name { display: none; }
.sidebar.collapsed .agent-item { padding: 8px 10px; justify-content: center; }
.sidebar.collapsed .agent-left { justify-content: center; gap: 0; }

@keyframes pulseGlow { 0%,100% { box-shadow: 0 0 0 0 rgba(239,68,68,.4) } 50% { box-shadow: 0 0 0 6px rgba(239,68,68,0) } }
@keyframes pulseRing { 0%,100% { box-shadow: 0 0 0 0 var(--c) } 50% { box-shadow: 0 0 0 4px transparent } }

.settings-btn {
  margin: 8px;
  padding: 9px 12px;
  display: flex; align-items: center; gap: 10px;
  background: transparent;
  border: 1px solid var(--md-sys-color-outline-variant, #e4e4e7);
  border-radius: 8px;
  color: var(--md-sys-color-on-surface-variant, #52525b);
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  transition: background 0.12s ease, color 0.12s ease;
}
.settings-btn:hover { background: var(--md-sys-color-surface-container, #fafafa); color: var(--md-sys-color-on-surface, #09090b); }
.settings-btn i { font-size: 14px; }

</style>
