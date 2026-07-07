<template>
  <div class="hero">
    <h1 class="hero-title">多 Agent 协作</h1>
    <p class="hero-sub">产品需求落地平台</p>
    <p class="hero-desc">
      四位 AI Agent 各司其职、相互质询，将模糊需求逐条分析为可执行开发任务包
    </p>

    <button class="hero-cta" @click="handleStart">
      <i class="fas fa-wand-magic-sparkles"></i>
      开始分析
    </button>

    <div class="agent-grid">
      <div v-for="agent in agents" :key="agent.id"
           class="ag-card"
           :style="{ '--c': agent.primaryColor, '--c-soft': agentSoftColors[agent.id] }">
        <div class="agc-icon" :style="{ background: agent.primaryColor }">
          <i :class="agent.icon"></i>
        </div>
        <div class="agc-text">
          <span class="agc-name">{{ agent.name }}</span>
          <span class="agc-role">{{ agent.description }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { agents, agentSoftColors } from '../../config/agents'

const emit = defineEmits<{ (e: 'new-project'): void }>()

function handleStart() {
  emit('new-project')
}
</script>

<style scoped>
.hero {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  text-align: center; padding: 48px 32px; max-width: 720px; margin: 0 auto;
  gap: 16px;
}

.hero-title {
  font-size: 32px; font-weight: 700; color: var(--text-1);
  letter-spacing: -0.02em; margin: 0;
}
.hero-sub {
  font-size: 16px; font-weight: 500; color: var(--text-2); margin: 0;
}
.hero-desc {
  font-size: 14px; color: var(--text-2); line-height: 1.6;
  max-width: 65ch; margin: 8px 0 16px;
}
.hero-cta {
  padding: 10px 20px; border: 1px solid var(--accent); border-radius: var(--radius-md);
  background: var(--accent); color: var(--accent-on);
  font: inherit; font-size: 14px; font-weight: 500;
  cursor: pointer; display: inline-flex; align-items: center; gap: 8px;
  transition: background var(--transition-fast);
}
.hero-cta:hover { background: var(--accent-hover); border-color: var(--accent-hover); }

.agent-grid {
  display: grid; grid-template-columns: 1fr 1fr 1fr;
  gap: 12px; width: 100%; max-width: 640px; margin-top: 32px;
}
.ag-card {
  display: flex; align-items: center; gap: 12px;
  padding: 14px 16px; border-radius: var(--radius-md);
  background: var(--surface-0); border: 1px solid var(--border);
  text-align: left; transition: border-color var(--transition-fast), background var(--transition-fast);
}
.ag-card:hover {
  border-color: var(--c);
  background: var(--c-soft);
}
/* 不规则：第一个 card 占满整行 */
.ag-card:nth-child(1) { grid-column: 1 / -1; }
.agc-icon {
  width: 36px; height: 36px; border-radius: var(--radius-sm);
  display: flex; align-items: center; justify-content: center;
  color: white; font-size: 16px; flex-shrink: 0;
}
.agc-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.agc-name { font-size: 14px; font-weight: 600; color: var(--text-1); }
.agc-role { font-size: 12px; color: var(--text-2); line-height: 1.4; }
</style>