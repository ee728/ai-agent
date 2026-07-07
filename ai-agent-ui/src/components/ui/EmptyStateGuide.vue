<template>
  <div class="hero">
    <div class="hero-icon">
      <div class="hi-ring"></div>
      <span class="hi-emoji">⚡</span>
    </div>

    <div class="hero-title-block">
      <h1 class="ht-main">
        <span v-for="(c,i) in '多 Agent 协作'.split('')" :key="i" class="ht-char" :style="{animationDelay: i*60+'ms'}">{{c}}</span>
      </h1>
      <div class="ht-divider"><span></span></div>
      <p class="ht-sub">产品需求落地平台</p>
    </div>

    <p class="hero-desc">
      四位 AI Agent 各司其职、相互质询，将模糊需求逐条分析为可执行开发任务包
    </p>

    <div class="hero-actions">
      <button class="ha-btn" @click="handleStart">
        <i class="fas fa-wand-magic-sparkles"></i> 开始分析
      </button>
    </div>

    <div class="agent-lineup">
      <div v-for="agent in agents" :key="agent.id" class="al-card" :style="{ '--c': agent.primaryColor }">
        <div class="alc-avatar" :style="{ background: agent.primaryColor }">
          <i :class="agent.icon"></i>
        </div>
        <span class="alc-name">{{ agent.name }}</span>
        <span class="alc-role">{{ agent.description }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { agents } from '../../config/agents'

const emit = defineEmits<{ (e: 'new-project'): void }>()

function handleStart() {
  emit('new-project')
}
</script>

<style scoped>
.hero {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  text-align: center; padding: 32px 32px 48px; max-width: 680px; margin: 0 auto;
  opacity: 1 !important;
}
.hero-icon { position: relative; margin-bottom: 28px; }
.hi-ring {
  width: 80px; height: 80px; border-radius: 50%;
  background: conic-gradient(from 0deg, #4A90D9, #27AE60, #E67E22, #059669, #4A90D9);
  animation: spin 8s linear infinite; opacity: 0.1;
}
.hi-emoji {
  position: absolute; inset: 0; display: flex;
  align-items: center; justify-content: center; font-size: 34px;
}
.hero-title-block { margin-bottom: 14px; }
.ht-main { font-size: 32px; font-weight: 800; color: #111827; margin: 0; }
.ht-char { display: inline-block; opacity: 0; animation: charPop 0.4s ease forwards; }
@keyframes charPop {
  0% { opacity: 0; transform: translateY(20px) scale(0.5); }
  100% { opacity: 1; transform: translateY(0) scale(1); }
}
.ht-divider { display: flex; justify-content: center; margin: 12px 0; }
.ht-divider span { display: block; width: 48px; height: 3px; background: #d1d5db; border-radius: 2px; }
.ht-sub { font-size: 17px; font-weight: 500; color: #4b5563; margin: 0; }
.hero-desc { font-size: 13px; color: #9ca3af; line-height: 1.7; max-width: 440px; margin: 0 0 28px; }
.hero-actions { margin-bottom: 40px; }
.ha-btn {
  padding: 13px 36px; border: none; border-radius: 12px; cursor: pointer;
  font-size: 15px; font-weight: 600; display: inline-flex; align-items: center; gap: 8px;
  transition: all 0.2s ease; background: #1f2937; color: #fff;
  box-shadow: 0 2px 8px rgba(0,0,0,.1);
}
.ha-btn:hover { background: #111827; transform: translateY(-1px); }
.agent-lineup { display: flex; gap: 12px; flex-wrap: wrap; justify-content: center; }
.al-card {
  display: flex; flex-direction: column; align-items: center; gap: 4px;
  padding: 16px 20px; border-radius: 14px; background: #fff;
  border: 1px solid #e5e7eb; min-width: 88px;
}
.al-card:hover { border-color: var(--c); transform: translateY(-2px); }
.alc-avatar { width: 42px; height: 42px; border-radius: 12px; display: flex; align-items: center; justify-content: center; color: #fff; font-size: 18px; }
.alc-name { font-size: 13px; font-weight: 600; color: #1f2937; }
.alc-role { font-size: 10px; color: #9ca3af; line-height: 1.3; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
