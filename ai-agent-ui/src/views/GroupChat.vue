<template>
  <div class="group-chat">
    <MainSidebar
      activeMode="group"
      :currentAgentId="'clarifier'"
      @new-project="showCreateModal = true"
      :knowledgeMap="{}"
      :groupPhases="sidebarPhases"
      :currentSpeaker="currentSpeaker"
      :timelineItems="timelineItems"
      :stats="stats"
      :groupRunning="isRunning"
      :groupComplete="isComplete"
    />
    <div class="discussion-panel">
      <!-- 项目切换 -->
      <div v-if="projectStore.projectList.length > 0" class="gp-project-bar">
        <select :value="projectStore.currentProjectId" @change="switchProject(($event.target as HTMLSelectElement).value)" class="gp-select">
          <option v-for="p in projectStore.projectList" :key="p.project_id" :value="p.project_id">{{ p.name }}</option>
        </select>
        <button class="gp-new-btn" @click="showCreateModal = true">+</button>
      </div>

      <PhaseStepper :phases="circularPhases" />

      <!-- 未开始时的空状态 -->
      <div v-if="!isRunning && !isComplete && discussionItems.length === 0" class="group-empty">
        <div class="ge-icon">🏛️</div>
        <h2>多 Agent 协同讨论</h2>
        <p>点击下方"开始工作"，四个 AI Agent 将按议题制流程展开讨论</p>
        <div class="ge-agents">
          <span v-for="role in allAgentRoles" :key="role" class="ge-agent-dot" :style="{background:getAgentColor(role)}"></span>
        </div>
      </div>

      <div class="discussion-messages" ref="discussionRef" v-else>
        <div v-for="(item, i) in discussionItems" :key="i" :class="['discussion-item', item.type]"
          :style="{ '--agent-color': getAgentColor(item.agent) }">
          <!-- 系统消息 = 阶段横幅 -->
          <template v-if="item.type === 'system'">
            <div :class="['phase-banner', {
              'analysis': item.content.includes('需求分析'),
              'decompose': item.content.includes('技术拆解'),
              'debate': item.content.includes('对抗辩论')||item.content.includes('交锋'),
              'plan': item.content.includes('交付规划'),
              'done': item.content.includes('✅')||item.content.includes('共识'),
            }]">
              <div class="pb-line"></div>
              <span class="pb-text">{{ item.content }}</span>
              <div class="pb-line"></div>
            </div>
          </template>
          <!-- Agent 发言 -->
          <template v-else-if="item.type === 'agent-message'">
            <div class="debate-card" :class="getStanceClass(item.agent)">
              <div class="dc-avatar-col">
                <div class="dc-avatar" :style="{background:getAgentColor(item.agent)}">
                  <i :class="getAgentIcon(item.agent)"></i>
                </div>
                <div class="dc-role-tag" :style="{color:getAgentColor(item.agent)}">
                  {{ getStanceLabel(item.agent) }}
                </div>
              </div>
              <div class="dc-body">
                <div class="dc-header">
                  <span class="dc-name" :style="{color:getAgentColor(item.agent)}">{{ getAgentName(item.agent) }}</span>
                  <span class="dc-round-badge">R{{ item.round }}</span>
                </div>
                <div v-for="(card, ci) in parseAgentCards(item.content)" :key="ci"
                  :class="['insight-chip', card.type]" :style="{'--c':getAgentColor(item.agent)}">
                  <span class="ic-icon">{{ card.icon }}</span>
                  <span class="ic-text">{{ card.text }}</span>
                </div>
              </div>
            </div>
          </template>
          <!-- 对抗发现 -->
          <template v-else-if="item.type === 'adversarial'">
            <div :class="['attack-card', item.severity]">
              <div class="atk-arrow">
                <i class="fas fa-bolt"></i>
              </div>
              <div class="atk-body">
                <div class="atk-header">
                  <span class="atk-severity">{{ item.severity==='critical'?'🔴 致命缺陷':item.severity==='major'?'🟠 重要发现':'🟡 改进建议' }}</span>
                  <span class="atk-agent">审查师</span>
                </div>
                <span class="atk-text">{{ item.content }}</span>
              </div>
            </div>
          </template>
        </div>
        <div v-if="currentSpeaker && streamingContent" class="debate-card streaming-card" :class="getStanceClass(currentSpeaker)">
          <div class="dc-avatar-col">
            <div class="dc-avatar live-pulse" :style="{background:getAgentColor(currentSpeaker)}">
              <i :class="getAgentIcon(currentSpeaker)"></i>
            </div>
            <span class="live-badge">LIVE</span>
          </div>
          <div class="dc-body">
            <div class="dc-header">
              <span class="dc-name" :style="{color:getAgentColor(currentSpeaker)}">{{ getAgentName(currentSpeaker) }} 发言中...</span>
            </div>
            <div v-for="(card, ci) in parseAgentCards(streamingContent)" :key="ci"
              :class="['insight-chip', card.type]" :style="{'--c':getAgentColor(currentSpeaker)}">
              <span class="ic-icon">{{ card.icon }}</span>
              <span class="ic-text">{{ card.text }}<span v-if="ci === parseAgentCards(streamingContent).length-1" class="typewriter-cursor">|</span></span>
            </div>
          </div>
        </div>
      </div>

      <TimelineBar
        v-if="discussionItems.length > 0"
        :discussionItems="discussionItems"
        :currentSpeaker="currentSpeaker"
        @jump-to="jumpToItem"
      />

      <div class="discussion-actions">
        <button v-if="!isRunning && !isComplete" class="btn-start" @click="startDiscussion">
          <i class="fas fa-play"></i> 开始工作
        </button>
        <button v-if="isComplete" class="btn-restart" @click="resetAndRestart"><i class="fas fa-redo"></i> 重新讨论</button>
        <button v-if="isComplete" class="btn-correct" @click="showCorrection=!showCorrection"><i class="fas fa-edit"></i> 人工修正</button>
      </div>
    </div>

    <div class="side-panel" v-if="isRunning || isComplete || discussionItems.length > 0">
      <!-- 议程树 -->
      <AgendaTree
        :categories="agendaCategories"
        :activeTopicIdx="activeTopicIdx"
      />

      <!-- Agent 状态 -->
      <div class="dash-card">
        <h3>Agent 状态</h3>
        <div v-for="role in allAgentRoles" :key="role" :class="['agent-row',{speaking:currentSpeaker===role,done:timelineItems.some(t=>t.agent===role)}]" :style="{'--c':getAgentColor(role)}">
          <div class="ar-dot"></div>
          <span class="ar-name">{{ getAgentName(role) }}</span>
          <span class="ar-state">{{ currentSpeaker===role?'💬':timelineItems.some(t=>t.agent===role)?'✓':'' }}</span>
        </div>
      </div>

      <!-- 实时统计 -->
      <div class="dash-card">
        <h3>实时统计</h3>
        <div class="stat-grid">
          <div class="sg-item" style="--c:var(--clarifier)"><span class="sg-num">{{ stats.functional }}</span><span class="sg-lbl">功能点</span></div>
          <div class="sg-item" style="--c:var(--decomposer)"><span class="sg-num">{{ stats.technical }}</span><span class="sg-lbl">任务</span></div>
          <div class="sg-item" style="--c:var(--reviewer)"><span class="sg-num">{{ stats.quality }}</span><span class="sg-lbl">审查</span></div>
          <div class="sg-item" style="--c:var(--planner)"><span class="sg-num">{{ stats.planning }}</span><span class="sg-lbl">规划</span></div>
        </div>
      </div>

      <div class="dash-card" v-if="isComplete">
        <button class="btn-start" @click="$router.push('/results')" style="width:100%">
          <i class="fas fa-clipboard-check"></i> 查看结果 & 导出
        </button>
      </div>
    </div>
  </div>

  <DecisionGate
    :visible="showDecisionGate"
    :items="gateItems"
    @close="showDecisionGate = false"
    @submit="onGateSubmit"
    @go-results="$router.push('/results')"
  />
  <ProjectCreateModal
    :visible="showCreateModal"
    @close="showCreateModal = false"
    @created="showCreateModal = false"
  />
</template>

<script setup lang="ts">
import { ref, reactive, computed, nextTick, onUnmounted, onMounted } from 'vue'
import MainSidebar from '../components/sidebar/MainSidebar.vue'
import TimelineBar from '../components/chat/TimelineBar.vue'
import PhaseStepper from '../components/group/PhaseStepper.vue'
import DecisionGate from '../components/ui/DecisionGate.vue'
import ProjectCreateModal from '../components/ui/ProjectCreateModal.vue'
import AgendaTree from '../components/group/AgendaTree.vue'
import type { CategoryItem, TopicItem } from '../components/group/AgendaTree.vue'
import { useAgentStore } from '../stores/agentStore'
import { useGroupStore } from '../stores/groupStore'
import { useProjectStore } from '../stores/projectStore'
import { streamGroupChat, streamGroupCorrect } from '../api/client'
import type { AgentRole } from '../types'

const agentStore = useAgentStore()
const groupStore = useGroupStore()
const projectStore = useProjectStore()

function switchProject(pid: string) {
  projectStore.switchProject(pid)
  discussionItems.value = []; timelineItems.value = []
  isComplete.value = false; isRunning.value = false
  agendaCategories.value = []; currentSpeaker.value = null
  streamingContent.value = ''
  Object.assign(stats, {functional:0,technical:0,quality:0,planning:0})
  // 等 projectId 更新后加载新项目历史
  setTimeout(() => loadHistory(), 100)
}

const isRunning = ref(false); const isComplete = ref(false)
const currentSpeaker = ref<AgentRole|null>(null); const currentRound = ref(0)
const streamingContent = ref(''); const projectId = computed(()=>projectStore.projectId)
const discussionRef = ref<HTMLElement|null>(null)
const showCorrection = ref(false); const correctionText = ref(''); const correctionScope = ref<'specific'|'broad'>('specific')
const showDecisionGate = ref(false)
const showCreateModal = ref(false)
const allAgentRoles: AgentRole[] = ['clarifier','decomposer','reviewer','planner']

// 议题制状态
const agendaCategories = ref<CategoryItem[]>([])
const activeTopicIdx = ref<{ cat: number; topic: number } | null>(null)

// DecisionGate items extracted from discussion conclusions
const gateItems = computed(() => {
  const items: { text: string; agent: string; color: string; status: 'pending' }[] = []
  for (const d of discussionItems.value) {
    if (d.type !== 'agent-message') continue
    const text = d.content.replace(/<!--think-->[\s\S]*?<!--\/think-->/g, '')
    const lines = text.split('\n').filter(l => l.trim().length > 10)
    for (const l of lines.slice(0, 8)) {
      // 匹配各种结论标记：emoji开头、编号、关键动词
      if (l.match(/^[📌✅⚠🔍🎯📋🔴🟠🟡]/) || l.match(/^(核心|关键|风险|验收|建议|方案|任务|功能|问题)/) || l.length > 20) {
        items.push({
          text: l.replace(/^[📌✅⚠🔍🎯📋🔴🟠🟡]\s*/, '').replace(/\*\*/g, '').trim().slice(0, 120),
          agent: getAgentName(d.agent),
          color: getAgentColor(d.agent),
          status: 'pending',
        })
      }
    }
  }
  return items.slice(0, 15)
})

function onGateSubmit(approved: any[], rejected: any[]) {
  discussionItems.value.push({
    type: 'system',
    content: `✅ 人工审核完成: ${approved.length} 条确认, ${rejected.length} 条驳回`,
  })
  showDecisionGate.value = false
}

// Sidebar phases with agent names
const sidebarPhases = computed(()=>[
  {role:'clarifier',label:'需求分析',agentName:'需求澄清师',color:'#4A90D9',active:currentSpeaker.value==='clarifier',done:timelineItems.value.some(t=>t.agent==='clarifier')},
  {role:'decomposer',label:'技术拆解',agentName:'技术拆解师',color:'#27AE60',active:currentSpeaker.value==='decomposer',done:timelineItems.value.some(t=>t.agent==='decomposer')},
  {role:'reviewer',label:'质量审查',agentName:'质量审查师',color:'#E67E22',active:currentSpeaker.value==='reviewer',done:timelineItems.value.some(t=>t.agent==='reviewer')},
  {role:'planner',label:'交付规划',agentName:'交付规划师',color:'#8E44AD',active:currentSpeaker.value==='planner',done:timelineItems.value.some(t=>t.agent==='planner')},
])

// 圆形指示器版本（替代线性）
const circularPhases = computed(()=>[
  {role:'clarifier',label:'需求分析',agentName:'需求澄清师',color:'#4A90D9',icon:'fas fa-search',active:currentSpeaker.value==='clarifier',done:timelineItems.value.some(t=>t.agent==='clarifier')},
  {role:'decomposer',label:'技术拆解',agentName:'技术拆解师',color:'#27AE60',icon:'fas fa-code',active:currentSpeaker.value==='decomposer',done:timelineItems.value.some(t=>t.agent==='decomposer')},
  {role:'reviewer',label:'质量审查',agentName:'质量审查师',color:'#E67E22',icon:'fas fa-shield-halved',active:currentSpeaker.value==='reviewer',done:timelineItems.value.some(t=>t.agent==='reviewer')},
  {role:'planner',label:'交付规划',agentName:'交付规划师',color:'#8E44AD',icon:'fas fa-clipboard-list',active:currentSpeaker.value==='planner',done:timelineItems.value.some(t=>t.agent==='planner')},
])

const phases = computed(()=>[
  {role:'clarifier',label:'需求分析',color:'#4A90D9',active:currentSpeaker.value==='clarifier',done:timelineItems.value.some(t=>t.agent==='clarifier')},
  {role:'decomposer',label:'技术拆解',color:'#27AE60',active:currentSpeaker.value==='decomposer',done:timelineItems.value.some(t=>t.agent==='decomposer')},
  {role:'reviewer',label:'质量审查',color:'#E67E22',active:currentSpeaker.value==='reviewer',done:timelineItems.value.some(t=>t.agent==='reviewer')},
  {role:'planner',label:'交付规划',color:'#8E44AD',active:currentSpeaker.value==='planner',done:timelineItems.value.some(t=>t.agent==='planner')},
])

interface DiscussionItem { type:'agent-message'|'adversarial'|'system'; agent?:AgentRole; content:string; round?:number; severity?:string }
const discussionItems = ref<DiscussionItem[]>([])
const timelineItems = ref<{agent:AgentRole;round:number}[]>([])
const stats = reactive({functional:0,technical:0,quality:0,planning:0})

// === 直接 localStorage 操作（不用 store，避免循环依赖和 ESM 问题）===
function histKey() { return `qunce_group_${projectStore.projectId || 'none'}` }
function saveHistory() {
  try { localStorage.setItem(histKey(), JSON.stringify({ items: discussionItems.value, timeline: timelineItems.value })) } catch {}
}
function loadHistory() {
  try {
    const raw = localStorage.getItem(histKey())
    if (raw) {
      const data = JSON.parse(raw)
      discussionItems.value = data.items || []
      timelineItems.value = data.timeline || []
      // 恢复统计
      stats.functional=0; stats.technical=0; stats.quality=0; stats.planning=0
      for (const d of discussionItems.value) {
        if (d.agent==='clarifier') stats.functional++
        else if (d.agent==='decomposer') stats.technical++
        else if (d.agent==='reviewer') stats.quality++
        else if (d.agent==='planner') stats.planning++
      }
      if (discussionItems.value.length > 0) isComplete.value = true
      return true
    }
  } catch {}
  return false
}

function getAgentColor(r?:AgentRole){return agentStore.getAgent(r!)?.primaryColor||'#999'}
function getAgentIcon(r?:AgentRole){return agentStore.getAgent(r!)?.icon||'fas fa-robot'}
function getAgentName(r?:AgentRole){return agentStore.getAgent(r!)?.name||'Agent'}
function getStanceClass(r?:AgentRole):string{
  if(r==='reviewer') return 'adversarial'
  if(r==='planner') return 'synthesis'
  return 'constructive'
}
function getStanceLabel(r?:AgentRole):string{
  if(r==='clarifier') return '分析'
  if(r==='decomposer') return '构建'
  if(r==='reviewer') return '对抗'
  if(r==='planner') return '综合'
  return ''
}

interface OutputCard { icon:string; text:string; type:string }
function parseAgentCards(content:string):OutputCard[]{
  const cards:OutputCard[]=[]
  const text=content.replace(/<!--think-->[\s\S]*?<!--\/think-->/g,'')
  const lines=text.split('\n')
  // 更多视觉图标映射
  const iconMap:Record<string,string>={'目标':'🎯','核心':'💎','功能':'⚙️','需求':'📋','技术':'🔧','方案':'🏗️','架构':'🏛️','设计':'🎨','接口':'🔌','数据':'🗄️','性能':'⚡','安全':'🔒','测试':'🧪','质量':'✅','风险':'⚠️','问题':'🔍','依赖':'🔗','部署':'🚀','监控':'📊','文档':'📝','建议':'💡','步骤':'📌','总结':'📊','背景':'📖','场景':'🎬','约束':'⛓️','验收':'✅','标准':'📏'}
  function findIcon(t:string):string{for(const[k,v]of Object.entries(iconMap)){if(t.includes(k))return v}return '📌'}
  for(const line of lines){
    let t=line.trim(); if(!t||t.length<4) continue
    // 去掉所有原始标记: FP-xxx Px], **FP-xxx**, [P0] 等
    t=t.replace(/^FP[\-\s]*\d+\**\s*P?\]?\d?\]?\s*/i,'')
    t=t.replace(/^\[P[012]\]\**\s*/,'')
    t=t.replace(/^\d+[\.\)]\**\s*/,'')     // 编号 "1. " "1) "
    t=t.replace(/\*\*/g,'')
    t=t.replace(/\*([^*]+)\*/g,'$1')       // 单星号 *text*
    t=t.replace(/^[\-\*]\s*/,'')
    t=t.replace(/P[012]\]?$/,'')            // 行尾残留 P0] P1]
    if(!t||t.length<4) continue
    // 标题行
    if(t.match(/^#{1,3}\s/)){cards.push({icon:'📋',text:t.replace(/^#+\s*/,'').trim(),type:'heading'}); continue}
    // Emoji 开头 → 高亮
    if(t.match(/^[📌✅⚠🔍🎯📋🔴🟠🟡📦📊📎🎉💡🔧🔒⚡🧪🏗️🎨🗺️📝🚀💎⚙️🏛️🔌🗄️📋🔗📖🎬⛓️]/)){cards.push({icon:t.slice(0,2),text:t.slice(2).trim(),type:'highlight'}); continue}
    // 任务类 ([P0]/[P1]/[P2] 标签)
    if(/\[P0\]/.test(t)){cards.push({icon:'🔴',text:t.replace(/\[P[012]\]/,'').trim(),type:'task',} as any); continue}
    if(/\[P1\]/.test(t)){cards.push({icon:'🟡',text:t.replace(/\[P[012]\]/,'').trim(),type:'task'}); continue}
    if(/\[P2\]/.test(t)){cards.push({icon:'🟢',text:t.replace(/\[P[012]\]/,'').trim(),type:'task'}); continue}
    // AC-xxx 验收标准
    if(/AC[\-\s]*\d+/.test(t)){cards.push({icon:'✅',text:t.replace(/AC[\-\s]*\d+\**\s*/,'').trim(),type:'success'}); continue}
    // 包含关键术语的行 → 自动分配图标
    const icon=findIcon(t)
    if(icon!=='📌'){cards.push({icon,text:t,type:'key'}); continue}
    // 普通行 → 列表项
    cards.push({icon:'•',text:t,type:'list'})
  }
  if(!cards.length&&text.trim()) cards.push({icon:'💬',text:text.trim().slice(0,300),type:'raw'})
  return cards.slice(0,30)
}

let _abort:any=null
function startDiscussion(){
  if(isRunning.value) return
  if(!projectId.value){
    discussionItems.value.push({type:'system',content:'⚠️ 请先在首页创建项目后再开始讨论'})
    return
  }
  isRunning.value=true; isComplete.value=false
  discussionItems.value=[]; timelineItems.value=[]
  agendaCategories.value=[]; activeTopicIdx.value=null
  if (projectStore.currentProject) {
    projectStore.currentProject.public_conclusions = []
    projectStore.currentProject.corrections = []
  }
  groupStore.reset()
  Object.assign(stats,{functional:0,technical:0,quality:0,planning:0})
  saveHistory()
  currentSpeaker.value=null; currentRound.value=0; streamingContent.value=''
  _abort=streamGroupChat(projectId.value,(eventType,data)=>{
    switch(eventType){
      case 'agent_start': currentSpeaker.value=data.agent_role; currentRound.value=data.round_number||(currentRound.value+1); streamingContent.value=''; break
      case 'token': streamingContent.value+=(data.content||''); scrollDown(); break
      case 'conclusion':
        if(data.conclusion){
          const r=data.agent_role
          if(r==='clarifier') stats.functional++; else if(r==='decomposer') stats.technical++
          else if(r==='reviewer') stats.quality++; else if(r==='planner') stats.planning++
        }; break
      case 'adversarial_finding':
        if(data.adversarial_finding){const f=data.adversarial_finding
          discussionItems.value.push({type:'adversarial',agent:'reviewer',content:`${f.finding} → ${f.suggestion||''}`,severity:f.severity})}; break
      // 议题制新事件
      case 'agenda_created':
        if(data.agenda&&data.agenda.categories){
          agendaCategories.value=data.agenda.categories.map((c:any)=>({
            name:c.name,topics:(c.topics||[]).map((t:any)=>({name:t.name,status:'pending' as const}))
          }))
        }; break
      case 'category_start':
        discussionItems.value.push({type:'system',content:`📂 进入类别: ${data.category_name||''}（${data.topic_count||0} 个议题）`})
        if(data.category_index!=null) activeTopicIdx.value={cat:data.category_index,topic:0}; break
      case 'topic_start':
        discussionItems.value.push({type:'system',content:`📍 议题: ${data.topic_name||''}`})
        if(data.category_index!=null&&data.topic_index!=null){
          activeTopicIdx.value={cat:data.category_index,topic:data.topic_index}
          // 标记当前议题为 active
          const cat=agendaCategories.value[data.category_index]
          if(cat&&cat.topics[data.topic_index]) cat.topics[data.topic_index].status='active'
        }; break
      case 'topic_resolved':
        if(data.topic_index!=null){
          const catIdx=activeTopicIdx.value?.cat??0
          const cat=agendaCategories.value[catIdx]
          if(cat&&cat.topics[data.topic_index]){
            cat.topics[data.topic_index].status='resolved'
          }
          discussionItems.value.push({type:'system',content:`✅ 议题已达成共识`})
          saveHistory()
        }; break
      case 'category_complete':
        discussionItems.value.push({type:'system',content:`📊 类别「${data.category_name||''}」讨论完成`})
        activeTopicIdx.value=null
        saveHistory(); break
      case 'agent_end':
        if(currentSpeaker.value&&streamingContent.value){
          discussionItems.value.push({type:'agent-message',agent:currentSpeaker.value,content:streamingContent.value,round:currentRound.value})
          timelineItems.value.push({agent:currentSpeaker.value,round:currentRound.value}); streamingContent.value=''
          // 更新统计计数
          const r=currentSpeaker.value
          if(r==='clarifier') stats.functional++
          else if(r==='decomposer') stats.technical++
          else if(r==='reviewer') stats.quality++
          else if(r==='planner') stats.planning++
          saveHistory()
        }; break
      case 'discussion_complete':
        isRunning.value=false; isComplete.value=true
        if(data.final_summary) discussionItems.value.push({type:'agent-message',agent:'planner',content:data.final_summary,round:currentRound.value})
        discussionItems.value.push({type:'system',content:'✅ 讨论完成！请审核 Agent 结论。'})
        currentSpeaker.value=null
        // 延迟弹出 DecisionGate
        setTimeout(() => { showDecisionGate.value = gateItems.value.length > 0 }, 500)
        break
      case 'system': discussionItems.value.push({type:'system',content:data.content||''}); break
      case 'error': discussionItems.value.push({type:'system',content:'❌ '+data.error}); isRunning.value=false; break
    }
  },(err)=>{discussionItems.value.push({type:'system',content:'连接失败，请检查后端'}); isRunning.value=false})
}

function resetAndRestart(){if(_abort){_abort();_abort=null} isComplete.value=false; discussionItems.value=[]; timelineItems.value=[]; startDiscussion()}

function scrollDown(){nextTick(()=>{if(discussionRef.value) discussionRef.value.scrollTop=discussionRef.value.scrollHeight})}
function jumpToItem(index: number) {
  nextTick(() => {
    if (discussionRef.value) {
      const children = discussionRef.value.children
      if (children[index]) {
        children[index].scrollIntoView({ behavior: 'smooth', block: 'center' })
      }
    }
  })
}
onMounted(() => {
  loadHistory()
  window.addEventListener('project-switched', () => {
    discussionItems.value = []; timelineItems.value = []
    isComplete.value = false; isRunning.value = false
    agendaCategories.value = []; currentSpeaker.value = null
    streamingContent.value = ''
    Object.assign(stats, {functional:0,technical:0,quality:0,planning:0})
    // 重新加载新项目的历史
    setTimeout(() => loadHistory(), 100)
  })
})

onUnmounted(() => { saveHistory() })
</script>

<style scoped>
.group-chat{display:flex;height:100%;overflow:hidden;background:#f8f9fb;width:100%}
.discussion-panel{flex:1;display:flex;flex-direction:column;min-width:0;min-height:0;height:100%;width:100%}
/* 项目切换条 */
.gp-project-bar{display:flex;gap:6px;padding:8px 16px;background:var(--md-sys-color-surface);border-bottom:1px solid var(--md-sys-color-outline-variant);flex-shrink:0}
.gp-select{flex:1;padding:6px 10px;border-radius:8px;border:1px solid var(--md-sys-color-outline-variant);background:var(--md-sys-color-surface);font-size:12px;color:var(--md-sys-color-on-surface)}
.gp-new-btn{width:28px;height:28px;border:none;border-radius:8px;background:var(--brand-gradient);color:#fff;font-size:16px;cursor:pointer;flex-shrink:0}
.side-panel{width:280px;flex-shrink:0;padding:12px;overflow-y:auto;display:flex;flex-direction:column;gap:10px;border-left:1px solid var(--md-sys-color-outline-variant);height:100%;background:var(--md-sys-color-surface-container)}

/* ===== 未开始空状态 ===== */
.group-empty {
  flex: 1; display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  text-align: center; padding: 40px; color: #6b7280;
}
.ge-icon { font-size: 56px; margin-bottom: 16px; opacity: 0.6; }
.group-empty h2 { font-size: 22px; font-weight: 700; color: #374151; margin: 0 0 8px; }
.group-empty p { font-size: 14px; max-width: 360px; line-height: 1.6; margin: 0 0 24px; }
.ge-agents { display: flex; gap: 8px; }
.ge-agent-dot { width: 12px; height: 12px; border-radius: 50%; opacity: 0.5; }

/* ===== 阶段横幅 ===== */
.phase-banner{display:flex;align-items:center;gap:12px;padding:6px 20px;animation:bannerIn .5s ease}
.phase-banner.analysis{--pb-color:#4A90D9}.phase-banner.decompose{--pb-color:#27AE60}
.phase-banner.debate{--pb-color:#E67E22}.phase-banner.plan{--pb-color:#8E44AD}
.phase-banner.done{--pb-color:#16a34a}
.pb-line{flex:1;height:1px;background:var(--pb-color,#ddd);opacity:0.3}
.pb-text{font-size:12px;font-weight:700;color:var(--pb-color,#666);white-space:nowrap;text-transform:uppercase;letter-spacing:1px}

/* ===== 讨论消息区 ===== */
.discussion-messages{flex:1;overflow-y:auto;padding:16px 24px;display:flex;flex-direction:column;gap:16px;min-height:0}

/* ===== 辩论卡片 ===== */
.debate-card{display:flex;gap:14px;animation:slideIn .4s ease;padding:0}
.debate-card.constructive{--card-glow:rgba(39,174,96,.08)}
.debate-card.adversarial{--card-glow:rgba(230,126,34,.1)}
.debate-card.synthesis{--card-glow:rgba(142,68,173,.08)}
.streaming-card{border:1px dashed var(--agent-color,#ff6b6b);border-radius:16px;padding:14px;background:rgba(255,255,255,.6);animation:slideIn .3s ease,borderPulse 2s infinite}

.dc-avatar-col{display:flex;flex-direction:column;align-items:center;gap:4px;width:52px;flex-shrink:0}
.dc-avatar{width:44px;height:44px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;font-size:18px;box-shadow:0 4px 12px rgba(0,0,0,.1)}
.live-pulse{animation:avatarPulse 1.2s ease-in-out infinite}
.dc-role-tag{font-size:9px;font-weight:700;text-transform:uppercase}
.live-badge{font-size:9px;background:#ef4444;color:#fff;padding:1px 6px;border-radius:6px;animation:pulseBadge 1s infinite}

.dc-body{flex:1;min-width:0}
.dc-header{display:flex;align-items:center;gap:8px;margin-bottom:8px}
.dc-name{font-weight:700;font-size:15px}
.dc-round-badge{font-size:10px;background:var(--md-sys-color-surface-container-highest);padding:2px 8px;border-radius:8px;color:var(--md-sys-color-on-surface-variant)}

/* ===== 洞察卡片 ===== */
.insight-chip {
  display: flex; align-items: flex-start; gap: 10px;
  padding: 11px 15px; border-radius: 12px;
  font-size: 13px; line-height: 1.65; margin-bottom: 7px;
  background: var(--md-sys-color-surface);
  box-shadow: 0 1px 3px rgba(0,0,0,.03);
  transition: all .25s;
  border: 1px solid transparent;
}
.insight-chip:hover {
  transform: translateX(3px);
  box-shadow: 0 3px 12px rgba(0,0,0,.06);
}
/* 高亮类 (带颜色条) */
.insight-chip.highlight {
  background: linear-gradient(135deg, #fffbeb, #fff7ed);
  border-left: 4px solid #f59e0b;
}
.insight-chip.task {
  background: linear-gradient(135deg, #fef2f2 0%, #fff7ed 100%);
  border-left: 4px solid #ef4444;
}
.insight-chip.key {
  background: linear-gradient(135deg, #eff6ff, #eef2ff);
  border-left: 4px solid #3b82f6;
}
.insight-chip.heading {
  background: linear-gradient(135deg, #faf5ff, #f5f3ff);
  font-weight: 700; font-size: 14px; padding: 14px 18px;
  border-left: 4px solid #a855f7;
  letter-spacing: 0.01em;
}
.insight-chip.success {
  background: linear-gradient(135deg, #f0fdf4, #ecfdf5);
  border-left: 4px solid #22c55e;
}
.insight-chip.list {
  background: transparent;
  border: none; box-shadow: none;
  padding: 3px 15px; font-size: 13px;
  color: var(--md-sys-color-on-surface-variant);
}
.insight-chip.raw {
  background: color-mix(in srgb, var(--c) 5%, #fff);
  border: 1px solid color-mix(in srgb, var(--c) 15%, transparent);
}
.ic-icon { flex-shrink: 0; font-size: 16px; margin-top: 1px; }
.ic-text { color: var(--md-sys-color-on-surface); line-height: 1.6; }

/* ===== 不同 Agent 的卡片微调 ===== */
.debate-card.constructive .insight-chip {
  border-radius: 10px 14px 14px 10px;
}
.debate-card.adversarial .insight-chip {
  border-radius: 14px 10px 10px 14px;
}
.debate-card.synthesis .insight-chip {
  border-radius: 14px 14px 14px 14px;
}

/* ===== 攻击卡片（对抗发现） ===== */
.attack-card{display:flex;gap:10px;padding:12px 16px;border-radius:14px;animation:attackIn .5s ease;margin-left:52px}
.attack-card.critical{background:#fef2f2;border:2px solid rgba(239,68,68,.2);box-shadow:0 0 20px rgba(239,68,68,.08)}
.attack-card.major{background:#fff7ed;border:1px solid rgba(249,115,22,.15)}
.attack-card.minor{background:#fffbeb;border:1px solid rgba(234,179,8,.1)}
.atk-arrow{font-size:20px;color:#ef4444;flex-shrink:0;animation:boltPulse .8s ease-in-out infinite}
.attack-card.major .atk-arrow{color:#f59e0b}
.attack-card.minor .atk-arrow{color:#eab308}
.atk-body{flex:1}
.atk-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px}
.atk-severity{font-size:13px;font-weight:700}
.atk-agent{font-size:10px;color:var(--md-sys-color-on-surface-variant);background:var(--md-sys-color-surface);padding:2px 8px;border-radius:6px}
.atk-text{font-size:12px;color:var(--md-sys-color-on-surface);line-height:1.5}

/* ===== 操作栏 ===== */
.discussion-actions{padding:12px 24px;border-top:1px solid var(--md-sys-color-outline-variant);display:flex;gap:8px;align-items:center;flex-shrink:0;background:var(--md-sys-color-surface)}
.btn-start{padding:10px 28px;background:var(--brand-gradient,linear-gradient(135deg,#6366f1,#8b5cf6));color:#fff;border:none;border-radius:var(--coze-radius-lg,12px);cursor:pointer;font-weight:700;font-size:14px;box-shadow:0 4px 16px rgba(99,102,241,.3);transition:var(--coze-transition,.2s ease)}
.btn-start:hover:not(:disabled){transform:translateY(-2px);box-shadow:0 8px 24px rgba(99,102,241,.45)}
.btn-start:disabled{opacity:.4;cursor:not-allowed}
.btn-restart,.btn-correct{padding:8px 18px;background:var(--md-sys-color-surface);border:1px solid var(--md-sys-color-outline-variant);color:var(--md-sys-color-on-surface-variant);border-radius:18px;cursor:pointer;font-size:13px;font-weight:500}
.btn-restart:hover,.btn-correct:hover{border-color:#ff6b6b;color:#ff6b6b}

/* ===== 仪表盘 ===== */
.dash-card{background:var(--md-sys-color-surface);border-radius:12px;padding:12px 14px;border:1px solid var(--md-sys-color-outline-variant)}
.dash-card h3{font-size:13px;margin-bottom:8px;display:flex;align-items:center;gap:6px;color:var(--md-sys-color-on-surface)}
.agent-row{display:flex;align-items:center;gap:8px;padding:5px 0;font-size:12px}
.agent-row.speaking{background:var(--md-sys-color-surface-container-highest);margin:0 -8px;padding:5px 8px;border-radius:8px}
.ar-dot{width:6px;height:6px;border-radius:50%;background:var(--md-sys-color-outline-variant)}
.agent-row.speaking .ar-dot{background:var(--c);animation:pulseGlow 1s infinite}
.agent-row.done .ar-dot{background:var(--c)}
.ar-name{flex:1;font-weight:500;color:var(--md-sys-color-on-surface)}
.ar-state{font-size:11px}
.stat-grid{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.sg-item{text-align:center;padding:8px;background:var(--md-sys-color-surface-container);border-radius:8px}
.sg-num{font-size:22px;font-weight:700;color:var(--c);display:block}
.sg-lbl{font-size:10px;color:var(--md-sys-color-on-surface-variant)}

:root{--clarifier:#4A90D9;--decomposer:#27AE60;--reviewer:#E67E22;--planner:#8E44AD}

@keyframes slideIn{from{opacity:0;transform:translateX(-12px)}to{opacity:1;transform:translateX(0)}}
@keyframes bannerIn{from{opacity:0;transform:scaleY(0)}to{opacity:1;transform:scaleY(1)}}
@keyframes attackIn{from{opacity:0;transform:translateX(20px) scale(.95)}to{opacity:1;transform:translateX(0) scale(1)}}
@keyframes avatarPulse{0%,100%{box-shadow:0 0 0 0 var(--agent-color,rgba(255,107,107,.4))}50%{box-shadow:0 0 0 12px transparent}}
@keyframes pulseBadge{0%,100%{opacity:1}50%{opacity:.5}}
@keyframes blink{0%,100%{opacity:1}50%{opacity:0}}
@keyframes boltPulse{0%,100%{transform:scale(1)}50%{transform:scale(1.3)}}
@keyframes borderPulse{0%,100%{border-color:var(--agent-color,#ff6b6b);box-shadow:0 0 8px rgba(255,107,107,.15)}50%{border-color:transparent;box-shadow:none}}
@keyframes pulseGlow{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.4)}50%{box-shadow:0 0 0 6px rgba(239,68,68,0)}}
.typewriter-cursor{animation:blink 0.8s step-end infinite;color:var(--agent-color,#ff6b6b);font-weight:700;font-size:16px}
</style>
