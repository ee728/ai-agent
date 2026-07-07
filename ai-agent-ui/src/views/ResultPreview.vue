<template>
  <div class="app">
    <MainSidebar activeMode="results" :currentAgentId="'clarifier'" :knowledgeMap="{}" />
    <div class="result-page" ref="pageRef">
      <!-- ===== 头部英雄区 ===== -->
      <div class="rp-hero">
        <div class="rph-bg-shapes">
          <div class="rph-orb orb-1"></div>
          <div class="rph-orb orb-2"></div>
          <div class="rph-orb orb-3"></div>
        </div>
        <div class="rph-content">
          <div class="rph-breadcrumb">
            <i class="fas fa-fire"></i> 群策 · 交付包
          </div>
          <h1 class="rph-title">{{ projectStore.currentProject?.name || '未命名项目' }}</h1>
          <p class="rph-sub">多 Agent 协同分析完成 · {{ conclusions.length }} 条结构化结论 · 即刻可执行</p>
          <div class="rph-export-bar">
            <button class="rpe-btn primary" @click="openExport('html')">
              <i class="fas fa-globe"></i> HTML 报告
            </button>
            <button class="rpe-btn" @click="openExport('xlsx')">
              <i class="fas fa-table"></i> Excel 表格
            </button>
            <button class="rpe-btn" @click="openExport('md')">
              <i class="fas fa-file-code"></i> Markdown
            </button>
          </div>
        </div>
      </div>

      <!-- ===== KPI 指标带 ===== -->
      <div class="kpi-strip">
        <div class="ks-card" v-for="k in kpis" :key="k.label" :style="{'--c':k.color}">
          <div class="ks-icon-ring">
            <i :class="k.icon"></i>
          </div>
          <div class="ks-info">
            <span class="ks-num">{{ k.value }}</span>
            <span class="ks-label">{{ k.label }}</span>
          </div>
          <div class="ks-bar">
            <div class="ks-bar-fill" :style="{width: k.pct+'%', background: k.color}"></div>
          </div>
        </div>
      </div>

      <div class="rp-body" v-if="hasData">
        <!-- ===== 主网格 ===== -->
        <div class="rp-grid-main">
          <!-- 需求演进：双栏对比 -->
          <div class="rp-card hero-card">
            <div class="rpc-header">
              <h3><i class="fas fa-arrow-right-arrow-left"></i> 需求演进</h3>
              <span class="rpc-badge">AI 精炼</span>
            </div>
            <div class="compare-hero">
              <div class="ch-before">
                <div class="ch-label"><i class="fas fa-lightbulb"></i> 原始需求</div>
                <div class="ch-content">{{ originalReq || '未设置' }}</div>
                <div class="ch-tags">
                  <span v-for="v in detectedVague" :key="v" class="ch-vague-tag">{{ v }}</span>
                </div>
              </div>
              <div class="ch-arrow-col">
                <div class="ch-arrow-ring">
                  <i class="fas fa-arrow-right"></i>
                </div>
                <div class="ch-arrow-label">AI 熔炼</div>
              </div>
              <div class="ch-after">
                <div class="ch-label done"><i class="fas fa-check-circle"></i> 精炼产出</div>
                <div class="ch-content done">功能点 {{ kpis[0].value }} 个 · 技术任务 {{ kpis[1].value }} 条 · 验收标准 {{ kpis[2].value }} 项 · 风险项 {{ kpis[3].value }}</div>
                <div class="ch-highlights">
                  <span v-for="(h, hi) in refinedHighlights" :key="hi" class="ch-hl-chip">{{ h }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 右侧面板：Agent 贡献 + 快速导航 -->
          <div class="rp-side-cards">
            <div class="rp-card agent-donut-card">
              <h3><i class="fas fa-users"></i> Agent 贡献度</h3>
              <div class="donut-grid">
                <div v-for="role in agentRoles" :key="role" class="donut-item" :style="{'--c':getAgentColor(role)}">
                  <div class="donut-ring">
                    <svg viewBox="0 0 36 36">
                      <path class="donut-bg" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"/>
                      <path class="donut-fill" :stroke-dasharray="getAgentPct(role) + ', 100'" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"/>
                    </svg>
                    <span class="donut-num">{{ getAgentConclusionCount(role) }}</span>
                  </div>
                  <span class="donut-name">{{ getAgentName(role) }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- ===== 双列内容 ===== -->
        <div class="rp-grid-2col">
          <!-- 开发任务看板 -->
          <div class="rp-card">
            <div class="rpc-header">
              <h3><i class="fas fa-list-check"></i> 开发任务</h3>
              <span class="rpc-badge">{{ tasks.length }} 条</span>
            </div>
            <div class="task-board">
              <div v-for="t in tasks.slice(0, 8)" :key="t.id" :class="['tb-row', t.prio]">
                <span :class="['tb-prio-dot', t.prio]"></span>
                <span class="tb-prio-tag" :class="t.prio">{{ t.prio.toUpperCase() }}</span>
                <span class="tb-text">{{ t.text }}</span>
              </div>
              <div v-if="!tasks.length" class="empty-state">
                <i class="fas fa-inbox"></i> 暂无任务 — 完成群聊讨论后自动生成
              </div>
            </div>
          </div>

          <!-- 验收标准 + 风险矩阵 -->
          <div class="rp-card">
            <div class="rpc-header">
              <h3><i class="fas fa-check-double"></i> 验收标准 & 风险</h3>
              <span class="rpc-badge">{{ acItems.length + risks.length }} 条</span>
            </div>
            <div class="ac-risk-split">
              <!-- 验收标准 -->
              <div class="ars-section">
                <div class="ars-label"><i class="fas fa-check-circle"></i> 验收标准</div>
                <div v-for="(a, i) in acItems.slice(0, 6)" :key="'ac'+i" class="ars-row ac">
                  <i class="fas fa-check"></i> {{ a }}
                </div>
                <div v-if="!acItems.length" class="empty-state small">等待验收标准</div>
              </div>
              <!-- 风险 -->
              <div class="ars-section">
                <div class="ars-label risk"><i class="fas fa-exclamation-triangle"></i> 风险项</div>
                <div v-for="(r, i) in risks.slice(0, 6)" :key="'r'+i" :class="['ars-row', r.severity]">
                  <span :class="['ars-sev', r.severity]">
                    {{ r.severity === 'critical' ? '🔴' : r.severity === 'major' ? '🟠' : '🟡' }}
                  </span>
                  {{ r.text }}
                </div>
                <div v-if="!risks.length" class="empty-state small">无风险项</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Agent 详细贡献 -->
        <div class="rp-card">
          <div class="rpc-header">
            <h3><i class="fas fa-microchip"></i> Agent 详细输出</h3>
          </div>
          <div class="agent-detail-grid">
            <div v-for="role in agentRoles" :key="role" class="adg-card" :style="{'--c':getAgentColor(role)}">
              <div class="adg-head">
                <div class="adg-avatar" :style="{background:getAgentColor(role)}">
                  <i :class="getAgentIcon(role)"></i>
                </div>
                <div class="adg-meta">
                  <span class="adg-name">{{ getAgentName(role) }}</span>
                  <span class="adg-role">{{ getStanceLabel(role) }}</span>
                </div>
                <span class="adg-count">{{ getAgentConclusionCount(role) }}</span>
              </div>
              <div class="adg-conclusions">
                <div v-for="(c, ci) in getAgentConclusions(role, 4)" :key="ci" class="adgc-item">
                  <span class="adgc-dot" :style="{background:getAgentColor(role)}"></span>
                  {{ c }}
                </div>
                <div v-if="!getAgentConclusions(role, 1).length" class="adgc-empty">暂无输出</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- ===== 空状态 ===== -->
      <div v-else class="rp-empty-hero">
        <div class="rpeh-visual">
          <div class="rpeh-ring"></div>
          <div class="rpeh-icon">📋</div>
        </div>
        <h2>暂无交付结果</h2>
        <p>完成一次群聊讨论后，AI Agent 团队会为你自动生成完整交付包</p>
        <button class="rpeh-btn" @click="$router.push('/group')">
          <i class="fas fa-play"></i> 开始群聊讨论
        </button>
      </div>

      <div class="rp-footer">
        <span>群策 · 多智能体协同分析平台</span>
        <span>生成时间: {{ genTime }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import MainSidebar from '../components/sidebar/MainSidebar.vue'
import { useProjectStore } from '../stores/projectStore'
import { useAgentStore } from '../stores/agentStore'
import { getExportUrl, getProjectContext } from '../api/client'
import type { AgentRole } from '../types'

const projectStore = useProjectStore()
const agentStore = useAgentStore()
const originalReq = ref('')
const genTime = ref(new Date().toLocaleString())

const agentRoles: AgentRole[] = ['clarifier', 'decomposer', 'reviewer', 'planner']

onMounted(async () => {
  if (projectStore.projectId) {
    try {
      const ctx = await getProjectContext(projectStore.projectId)
      if (ctx) projectStore.setProject(ctx)
    } catch {}
  }
  const p = projectStore.currentProject
  if (p) {
    originalReq.value = p.original_requirement || ''
  }
  genTime.value = new Date().toLocaleString()
})

const hasData = computed(() => {
  const c = projectStore.currentProject?.public_conclusions
  return !!(c && c.length > 0)
})

const conclusions = computed(() => projectStore.currentProject?.public_conclusions || [])

// KPI 数据（包含百分比用于进度条）
const totalConclusions = computed(() => conclusions.value.length || 1)
const kpis = computed(() => {
  const fn = conclusions.value.filter(c => c.category === 'functional').length
  const tech = conclusions.value.filter(c => c.category === 'technical').length
  const qual = conclusions.value.filter(c => c.category === 'quality').length
  const plan = conclusions.value.filter(c => c.category === 'planning').length
  const max = Math.max(fn, tech, qual, plan, 1)
  return [
    { label: '功能点', value: fn, color: '#4A90D9', icon: 'fas fa-lightbulb', pct: Math.round(fn / max * 100) },
    { label: '技术任务', value: tech, color: '#27AE60', icon: 'fas fa-code', pct: Math.round(tech / max * 100) },
    { label: '质量检查', value: qual, color: '#E67E22', icon: 'fas fa-shield-halved', pct: Math.round(qual / max * 100) },
    { label: '交付规划', value: plan, color: '#059669', icon: 'fas fa-clipboard-list', pct: Math.round(plan / max * 100) },
  ]
})

const tasks = computed(() =>
  conclusions.value.filter(c => c.category === 'technical').map((c, i) => {
    const prio = c.content.includes('P0') || c.content.includes('核心') ? 'p0'
      : c.content.includes('P1') || c.content.includes('重要') ? 'p1' : 'p2'
    return { id: i, text: distill(c.content), prio }
  })
)

const acItems = computed(() =>
  conclusions.value.filter(c => c.category === 'quality').map(c => distill(c.content))
)

const risks = computed(() =>
  conclusions.value
    .filter(c => c.content.includes('风险') || c.content.includes('⚠') || c.content.includes('critical') || c.content.includes('致命') || c.content.includes('问题'))
    .map(c => ({
      text: distill(c.content),
      severity: c.content.includes('critical') || c.content.includes('致命') ? 'critical'
        : c.content.includes('⚠') || c.content.includes('major') || c.content.includes('重要') ? 'major' : 'minor',
    }))
)

// 检测模糊表述
const detectedVague = computed(() => {
  const text = originalReq.value || ''
  const vague: string[] = []
  const patterns: Record<string, RegExp> = {
    '可能': /可能/g, '尽量': /尽量/g, '尽快': /尽快/g,
    '差不多': /差不多/g, '大概': /大概/g, '也许': /也许/g,
    '应该': /应该/g, '左右': /左右/g, '基本上': /基本上/g,
  }
  for (const [word, re] of Object.entries(patterns)) {
    if (re.test(text)) vague.push(word)
  }
  return vague.slice(0, 6)
})

// 精炼后的高亮
const refinedHighlights = computed(() => {
  return conclusions.value.slice(0, 4).map(c => distill(c.content))
})

// 蒸馏函数：将原始结论精炼为简短摘要
function distill(text: string): string {
  let t = text
    .replace(/\*\*/g, '')                    // 去粗体
    .replace(/\[P[012]\]/g, '')              // 去优先级标记
    .replace(/^FP[\-\s]*\d+\s*/i, '')        // 去FP编号
    .replace(/^T[\-\s]*\d+\s*/i, '')         // 去T编号
    .replace(/^AC[\-\s]*\d+\s*/i, '')        // 去AC编号
    .replace(/^ADV[\-\s]*\d+\s*/i, '')       // 去ADV编号
    .replace(/^[\d\.\)\-\*\s]+/, '')          // 去行首编号
    .replace(/^[📌✅⚠🔍🎯📋🔴🟠🟡📦📊📎🎉💡🔧🔒⚡🧪🏗️🎨📝🚀💎📖🎬⛓️\s]+/, '') // 去行首emoji
    .trim()
  // 截断到合理长度并加省略号
  if (t.length > 80) t = t.slice(0, 80) + '…'
  return t || text.slice(0, 40)
}

function getAgentColor(r: AgentRole | string) { return agentStore.getAgent(r as AgentRole)?.primaryColor || '#999' }
function getAgentIcon(r: AgentRole | string) { return agentStore.getAgent(r as AgentRole)?.icon || 'fas fa-robot' }
function getAgentName(r: AgentRole | string) { return agentStore.getAgent(r as AgentRole)?.name || 'Agent' }
function getAgentConclusionCount(r: AgentRole | string) { return conclusions.value.filter(c => c.source_agent === r).length }
function getAgentConclusions(r: AgentRole | string, limit: number) {
  return conclusions.value
    .filter(c => c.source_agent === r)
    .slice(0, limit)
    .map(c => distill(c.content))
}
function getAgentPct(r: AgentRole | string) {
  const cnt = getAgentConclusionCount(r)
  return totalConclusions.value > 0 ? Math.round(cnt / totalConclusions.value * 100) : 0
}
function getStanceLabel(r: AgentRole | string) {
  const m: Record<string, string> = { clarifier: '需求分析', decomposer: '技术拆解', reviewer: '质量审查', planner: '交付规划' }
  return m[r] || ''
}

function openExport(format: 'html' | 'xlsx' | 'md') {
  if (projectStore.projectId) window.open(getExportUrl(projectStore.projectId, format), '_blank')
}
</script>

<style scoped>
.app { display: flex; height: 100vh; width: 100vw; background: #f8f9fb; overflow: hidden; }
.result-page { flex: 1; display: flex; flex-direction: column; overflow-y: auto; min-width: 0; }

/* ===== 英雄区 ===== */
.rp-hero {
  position: relative;
  padding: 48px 40px 36px;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
  overflow: hidden;
}
.rph-bg-shapes { position: absolute; inset: 0; pointer-events: none; }
.rph-orb {
  position: absolute; border-radius: 50%;
  filter: blur(80px); opacity: 0.15;
}
.orb-1 { width: 300px; height: 300px; background: #4A90D9; top: -80px; left: -60px; }
.orb-2 { width: 250px; height: 250px; background: #059669; bottom: -60px; right: 10%; }
.orb-3 { width: 200px; height: 200px; background: #E67E22; top: 50%; right: -40px; }
.rph-content { position: relative; z-index: 1; }
.rph-breadcrumb {
  font-size: 12px; color: rgba(255,255,255,.5); text-transform: uppercase;
  letter-spacing: 2px; margin-bottom: 12px; display: flex; align-items: center; gap: 6px;
}
.rph-breadcrumb i { color: #ff6b6b; }
.rph-title {
  font-size: 36px; font-weight: 800; color: #fff; margin: 0 0 8px;
  background: linear-gradient(135deg, #fff 30%, #a0c4ff);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  background-clip: text;
}
.rph-sub { font-size: 14px; color: rgba(255,255,255,.55); margin: 0 0 20px; }
.rph-export-bar { display: flex; gap: 10px; }
.rpe-btn {
  padding: 10px 22px; border: 1px solid rgba(255,255,255,.2); border-radius: 12px;
  background: rgba(255,255,255,.06); cursor: pointer; font-size: 13px; font-weight: 500;
  color: rgba(255,255,255,.8); display: flex; align-items: center; gap: 8px;
  transition: all .25s; backdrop-filter: blur(10px);
}
.rpe-btn:hover { background: rgba(255,255,255,.15); border-color: rgba(255,255,255,.35); transform: translateY(-1px); }
.rpe-btn.primary { background: linear-gradient(135deg, #ff6b6b, #ee5a24); border-color: transparent; color: #fff; box-shadow: 0 4px 20px rgba(255,107,107,.3); }
.rpe-btn.primary:hover { box-shadow: 0 8px 30px rgba(255,107,107,.45); transform: translateY(-2px); }

/* ===== KPI Strip ===== */
.kpi-strip {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 0;
  background: #fff; border-bottom: 1px solid #e5e7eb;
}
.ks-card {
  padding: 24px 28px; display: flex; flex-direction: column; gap: 10px;
  border-right: 1px solid #f3f4f6; position: relative;
}
.ks-card:last-child { border-right: none; }
.ks-icon-ring {
  width: 44px; height: 44px; border-radius: 14px;
  background: color-mix(in srgb, var(--c) 10%, transparent);
  display: flex; align-items: center; justify-content: center;
  font-size: 18px; color: var(--c);
}
.ks-info { display: flex; flex-direction: column; }
.ks-num { font-size: 36px; font-weight: 800; color: var(--c); line-height: 1; }
.ks-label { font-size: 12px; color: #6b7280; margin-top: 2px; text-transform: uppercase; letter-spacing: 0.5px; }
.ks-bar { height: 3px; background: #f3f4f6; border-radius: 2px; overflow: hidden; }
.ks-bar-fill { height: 100%; border-radius: 2px; transition: width 1.2s cubic-bezier(0.4, 0, 0.2, 1); }

/* ===== Body ===== */
.rp-body { padding: 24px 28px; display: flex; flex-direction: column; gap: 20px; }

/* Grid */
.rp-grid-main { display: flex; gap: 20px; }
.rp-grid-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }

/* Card */
.rp-card {
  background: #fff; border-radius: 20px; padding: 24px;
  border: 1px solid #e5e7eb; box-shadow: 0 1px 3px rgba(0,0,0,.04);
  transition: box-shadow .25s;
}
.rp-card:hover { box-shadow: 0 4px 20px rgba(0,0,0,.06); }
.rp-card.hero-card { flex: 1; }
.rpc-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; }
.rpc-header h3 { font-size: 16px; font-weight: 700; margin: 0; display: flex; align-items: center; gap: 8px; color: #111827; }
.rpc-badge {
  font-size: 11px; font-weight: 600; padding: 3px 10px; border-radius: 8px;
  background: #f3f4f6; color: #6b7280;
}

/* ===== Compare Hero ===== */
.compare-hero { display: flex; gap: 0; }
.ch-before, .ch-after { flex: 1; padding: 20px; border-radius: 16px; }
.ch-before { background: #fef2f2; border: 1px solid rgba(239,68,68,.1); }
.ch-after { background: #f0fdf4; border: 1px solid rgba(34,197,94,.1); }
.ch-label {
  font-size: 13px; font-weight: 700; margin-bottom: 12px;
  display: flex; align-items: center; gap: 6px; color: #dc2626;
}
.ch-label.done { color: #16a34a; }
.ch-content {
  font-size: 14px; line-height: 1.7; color: #374151; margin-bottom: 12px;
}
.ch-content.done { color: #064e3b; font-weight: 600; }
.ch-tags { display: flex; flex-wrap: wrap; gap: 6px; }
.ch-vague-tag {
  font-size: 11px; padding: 3px 10px; border-radius: 6px;
  background: #fee2e2; color: #dc2626; font-weight: 600;
}
.ch-highlights { display: flex; flex-wrap: wrap; gap: 6px; }
.ch-hl-chip {
  font-size: 11px; padding: 4px 10px; border-radius: 8px;
  background: color-mix(in srgb, #22c55e 10%, #fff);
  border: 1px solid rgba(34,197,94,.2); color: #166534;
}
.ch-arrow-col {
  display: flex; flex-direction: column; align-items: center;
  justify-content: center; padding: 0 20px; gap: 8px;
}
.ch-arrow-ring {
  width: 48px; height: 48px; border-radius: 50%;
  background: linear-gradient(135deg, #ff6b6b, #ee5a24);
  display: flex; align-items: center; justify-content: center;
  color: #fff; font-size: 18px; box-shadow: 0 4px 16px rgba(255,107,107,.35);
}
.ch-arrow-label {
  font-size: 11px; font-weight: 700; color: #ff6b6b;
  text-transform: uppercase; letter-spacing: 1px;
}

/* ===== Agent Donut ===== */
.rp-side-cards { width: 300px; flex-shrink: 0; }
.agent-donut-card {}
.donut-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.donut-item { display: flex; flex-direction: column; align-items: center; gap: 6px; }
.donut-ring { width: 52px; height: 52px; position: relative; }
.donut-ring svg { width: 100%; height: 100%; transform: rotate(-90deg); }
.donut-bg { fill: none; stroke: #f3f4f6; stroke-width: 3; }
.donut-fill {
  fill: none; stroke: var(--c); stroke-width: 3;
  stroke-linecap: round; transition: stroke-dasharray 1s ease;
}
.donut-num {
  position: absolute; inset: 0; display: flex;
  align-items: center; justify-content: center;
  font-size: 14px; font-weight: 800; color: var(--c);
}
.donut-name { font-size: 11px; font-weight: 600; color: #6b7280; }

/* ===== Task Board ===== */
.task-board { display: flex; flex-direction: column; gap: 4px; max-height: 400px; overflow-y: auto; }
.tb-row {
  display: flex; align-items: center; gap: 10px; padding: 10px 14px;
  border-radius: 10px; font-size: 13px; line-height: 1.5;
  background: #fafafa; transition: all .15s;
}
.tb-row:hover { background: #f3f4f6; }
.tb-row.p0 { background: #fef2f2; }
.tb-row.p1 { background: #fff7ed; }
.tb-row.p2 { background: #fafafa; }
.tb-prio-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.tb-prio-dot.p0 { background: #ef4444; box-shadow: 0 0 6px rgba(239,68,68,.4); }
.tb-prio-dot.p1 { background: #f59e0b; box-shadow: 0 0 6px rgba(245,158,11,.4); }
.tb-prio-dot.p2 { background: #22c55e; }
.tb-prio-tag {
  font-size: 10px; font-weight: 800; padding: 2px 8px; border-radius: 5px;
  flex-shrink: 0; letter-spacing: 0.3px;
}
.tb-prio-tag.p0 { background: #fee2e2; color: #dc2626; }
.tb-prio-tag.p1 { background: #ffedd5; color: #ea580c; }
.tb-prio-tag.p2 { background: #dcfce7; color: #16a34a; }
.tb-text { flex: 1; color: #374151; }

/* ===== AC & Risk ===== */
.ac-risk-split { display: flex; flex-direction: column; gap: 16px; }
.ars-section {}
.ars-label {
  font-size: 12px; font-weight: 700; text-transform: uppercase;
  letter-spacing: 0.5px; color: #16a34a; margin-bottom: 8px;
  display: flex; align-items: center; gap: 6px;
}
.ars-label.risk { color: #dc2626; }
.ars-row {
  font-size: 12px; padding: 5px 0; display: flex; align-items: flex-start; gap: 8px;
  color: #6b7280; line-height: 1.5;
}
.ars-row.ac i { color: #22c55e; flex-shrink: 0; margin-top: 3px; }
.ars-row.critical { color: #dc2626; font-weight: 600; }
.ars-row.major { color: #ea580c; }
.ars-sev { flex-shrink: 0; }

/* ===== Agent Detail Grid ===== */
.agent-detail-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
.adg-card {
  padding: 16px; border-radius: 14px;
  background: color-mix(in srgb, var(--c) 3%, #fff);
  border: 1px solid color-mix(in srgb, var(--c) 12%, transparent);
  transition: all .2s;
}
.adg-card:hover { border-color: color-mix(in srgb, var(--c) 30%, transparent); transform: translateY(-2px); box-shadow: 0 4px 14px rgba(0,0,0,.05); }
.adg-head { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
.adg-avatar { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center; color: #fff; font-size: 14px; }
.adg-meta { flex: 1; }
.adg-name { font-size: 13px; font-weight: 700; color: #111827; display: block; }
.adg-role { font-size: 10px; color: #9ca3af; }
.adg-count { font-size: 22px; font-weight: 800; color: var(--c); }
.adg-conclusions { display: flex; flex-direction: column; gap: 6px; }
.adgc-item { font-size: 12px; color: #4b5563; line-height: 1.5; display: flex; gap: 6px; }
.adgc-dot { width: 5px; height: 5px; border-radius: 50%; margin-top: 7px; flex-shrink: 0; }
.adgc-empty { font-size: 11px; color: #d1d5db; font-style: italic; }

/* ===== 空状态 ===== */
.rp-empty-hero {
  flex: 1; display: flex; flex-direction: column; align-items: center;
  justify-content: center; text-align: center; padding: 80px 40px;
}
.rpeh-visual { position: relative; margin-bottom: 28px; }
.rpeh-ring {
  width: 140px; height: 140px; border-radius: 50%;
  background: conic-gradient(from 0deg, #4A90D9, #27AE60, #E67E22, #059669, #4A90D9);
  animation: spin 8s linear infinite; opacity: .15;
}
.rpeh-icon {
  position: absolute; inset: 0; display: flex; align-items: center;
  justify-content: center; font-size: 56px;
}
.rp-empty-hero h2 { font-size: 24px; font-weight: 700; color: #111827; margin: 0 0 8px; }
.rp-empty-hero p { font-size: 14px; color: #6b7280; margin: 0 0 28px; max-width: 420px; }
.rpeh-btn {
  padding: 14px 36px; border: none; border-radius: 16px;
  background: linear-gradient(135deg, #ff6b6b, #ee5a24); color: #fff;
  cursor: pointer; font-size: 16px; font-weight: 700;
  display: inline-flex; align-items: center; gap: 10px;
  box-shadow: 0 6px 24px rgba(255,107,107,.35);
  transition: all .3s;
}
.rpeh-btn:hover { transform: translateY(-2px); box-shadow: 0 10px 32px rgba(255,107,107,.5); }

/* ===== Footer ===== */
.rp-footer {
  padding: 16px 28px; display: flex; justify-content: space-between;
  font-size: 11px; color: #9ca3af; border-top: 1px solid #e5e7eb;
}

@keyframes spin { to { transform: rotate(360deg); } }
.empty-state {
  padding: 20px; text-align: center; color: #9ca3af; font-size: 13px;
  display: flex; flex-direction: column; align-items: center; gap: 8px;
}
.empty-state.small { padding: 12px; font-size: 12px; }
.empty-state i { font-size: 22px; opacity: .4; }
</style>
