<template>
  <div class="timeline-bar" v-if="allAgents.length > 0">
    <button class="tl-nav-btn" @click="scrollLeft" :disabled="scrollPos <= 0">
      <i class="fas fa-chevron-left"></i>
    </button>
    <div class="tl-track" ref="trackRef" @wheel.prevent="onWheel">
      <div class="tl-segments" :style="{ transform: `translateX(-${scrollPos}px)` }">
        <div
          v-for="(seg, i) in allAgents"
          :key="seg.role"
          :class="['tl-segment', {
            active: seg.active,
            spoken: seg.spoken,
            pending: !seg.spoken
          }]"
          :style="{ '--c': seg.color }"
          @click="seg.lastIndex >= 0 && $emit('jump-to', seg.lastIndex)"
          :title="seg.tooltip"
        >
          <div class="tl-dot" :style="{ background: seg.color }">
            <div v-if="seg.active" class="tl-ripple"></div>
          </div>
          <span class="tl-label">{{ seg.shortName }}</span>
          <span v-if="seg.spoken" class="tl-count">{{ seg.speechCount }}</span>
        </div>
      </div>
      <!-- 当前位置指示器 (对齐到当前发言人的段位置) -->
      <div v-if="activeSegmentIdx >= 0" class="tl-cursor" :style="{ left: (activeSegmentIdx * segWidth + segWidth/2 - 5) + 'px' }"></div>
    </div>
    <button class="tl-nav-btn" @click="scrollRight" :disabled="scrollPos >= maxScroll">
      <i class="fas fa-chevron-right"></i>
    </button>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { AgentRole } from '../../types'
import { useAgentStore } from '../../stores/agentStore'

const props = defineProps<{
  discussionItems: { type: string; agent?: AgentRole; content: string; round?: number }[]
  currentSpeaker: AgentRole | null
}>()

defineEmits<{ (e: 'jump-to', index: number): void }>()

const agentStore = useAgentStore()
const segWidth = 80
const trackRef = ref<HTMLElement | null>(null)
const scrollPos = ref(0)

// 始终显示 4 个 Agent
const ALL_ROLES: AgentRole[] = ['clarifier', 'decomposer', 'reviewer', 'planner']

const allAgents = computed(() => {
  return ALL_ROLES.map(role => {
    const agent = agentStore.getAgent(role)
    // 统计该 agent 的发言次数和最后索引
    let speechCount = 0
    let lastIndex = -1
    props.discussionItems.forEach((item, i) => {
      if (item.type === 'agent-message' && item.agent === role) {
        speechCount++
        lastIndex = i
      }
    })

    const isActive = props.currentSpeaker === role

    return {
      role,
      shortName: agent?.shortName || role,
      color: agent?.primaryColor || '#999',
      spoken: speechCount > 0,
      speechCount,
      lastIndex,
      active: isActive,
      tooltip: `${agent?.name || role} — 发言 ${speechCount} 次${isActive ? ' (正在发言)' : ''}`,
    }
  })
})

// 当前发言人的段索引 (用于定位光标)
const activeSegmentIdx = computed(() => {
  if (!props.currentSpeaker) return -1
  return ALL_ROLES.indexOf(props.currentSpeaker)
})

const totalWidth = computed(() => ALL_ROLES.length * segWidth)
const maxScroll = computed(() => Math.max(0, totalWidth.value - 380))

watch(() => props.currentSpeaker, () => {
  // 自动滚动到当前发言人
  if (props.currentSpeaker) {
    const idx = ALL_ROLES.indexOf(props.currentSpeaker)
    const center = idx * segWidth - 160
    scrollPos.value = Math.max(0, Math.min(maxScroll.value, center))
  }
})

function scrollLeft() { scrollPos.value = Math.max(0, scrollPos.value - 200) }
function scrollRight() { scrollPos.value = Math.min(maxScroll.value, scrollPos.value + 200) }
function onWheel(e: WheelEvent) { scrollPos.value = Math.max(0, Math.min(maxScroll.value, scrollPos.value + e.deltaY)) }
</script>

<style scoped>
.timeline-bar {
  display: flex; align-items: center; gap: 4px;
  padding: 8px 12px;
  background: var(--md-sys-color-surface-container);
  border-top: 1px solid var(--md-sys-color-outline-variant);
  flex-shrink: 0; height: 72px;
}
.tl-nav-btn {
  width: 28px; height: 28px; border: none; border-radius: 50%;
  background: var(--md-sys-color-surface-container-highest);
  color: var(--md-sys-color-on-surface-variant); cursor: pointer;
  font-size: 10px; display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.tl-nav-btn:hover:not(:disabled) { background: var(--md-sys-color-secondary-container); }
.tl-nav-btn:disabled { opacity: 0.3; cursor: default; }

.tl-track {
  flex: 1; overflow: hidden; position: relative; height: 56px;
  display: flex; align-items: center;
}
.tl-segments {
  display: flex; gap: 6px; transition: transform 0.35s ease; align-items: center;
}

.tl-segment {
  display: flex; flex-direction: column; align-items: center; gap: 5px;
  width: 72px; padding: 8px 4px; border-radius: 12px; cursor: pointer;
  transition: all 0.25s; flex-shrink: 0;
  background: var(--md-sys-color-surface-container-low);
  position: relative;
}
.tl-segment:hover { background: var(--md-sys-color-surface-variant); transform: translateY(-2px); }
.tl-segment.pending { opacity: 0.4; cursor: default; }
.tl-segment.spoken { background: color-mix(in srgb, var(--c) 8%, var(--md-sys-color-surface-container-high)); }
.tl-segment.active {
  background: color-mix(in srgb, var(--c) 18%, transparent);
  box-shadow: 0 0 0 2px var(--c), 0 4px 16px color-mix(in srgb, var(--c) 20%, transparent);
  transform: translateY(-3px);
}

.tl-dot {
  width: 14px; height: 14px; border-radius: 50%; flex-shrink: 0;
  transition: all 0.3s;
  position: relative;
}
.tl-segment.pending .tl-dot { opacity: 0.35; }
.tl-segment.active .tl-dot {
  box-shadow: 0 0 14px var(--c);
}

/* 发言中的脉冲波纹 */
.tl-ripple {
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--c);
  animation: rippleOut 1.4s ease-out infinite;
  opacity: 0;
}
@keyframes rippleOut {
  0% { transform: scale(0.8); opacity: 0.8; }
  100% { transform: scale(2.2); opacity: 0; }
}

.tl-label {
  font-size: 10px; color: var(--md-sys-color-on-surface-variant);
  white-space: nowrap; font-weight: 500;
}
.tl-segment.active .tl-label {
  color: var(--c); font-weight: 700;
}

.tl-count {
  font-size: 11px; font-weight: 800; color: var(--c);
  background: color-mix(in srgb, var(--c) 15%, transparent);
  padding: 0px 6px; border-radius: 8px; line-height: 1.4;
}
.tl-segment.active .tl-count {
  background: var(--c); color: #fff;
}

.tl-cursor {
  position: absolute; bottom: 4px;
  width: 10px; height: 10px; border-radius: 50%;
  background: var(--md-sys-color-primary, #6750A4);
  box-shadow: 0 0 16px var(--md-sys-color-primary, #6750A4);
  transition: left 0.5s cubic-bezier(0.4, 0, 0.2, 1); z-index: 2;
  animation: cursorGlow 2s ease-in-out infinite;
}
@keyframes cursorGlow {
  0%, 100% { opacity: 0.7; transform: scale(1); }
  50% { opacity: 1; transform: scale(1.5); }
}
</style>
