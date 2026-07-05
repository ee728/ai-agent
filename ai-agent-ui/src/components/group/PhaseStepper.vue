<template>
  <div class="circular-stepper">
    <template v-for="(p, i) in phases" :key="p.role">
      <div :class="['cs-node', { active: p.active, done: p.done }]" :style="{ '--c': p.color }">
        <div class="cs-circle">
          <i v-if="p.done" class="fas fa-check"></i>
          <i v-else :class="p.icon"></i>
        </div>
        <div class="cs-label">
          <span class="cs-name">{{ p.label }}</span>
          <span class="cs-agent">{{ p.agentName }}</span>
        </div>
      </div>
      <div v-if="i < phases.length - 1" :class="['cs-connector', { active: p.done, partial: p.active }]" :style="{ '--c-from': p.color, '--c-to': phases[i+1].color }"></div>
    </template>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  phases: { role: string; label: string; agentName: string; color: string; icon: string; active: boolean; done: boolean }[]
}>()
</script>

<style scoped>
.circular-stepper {
  display: flex; align-items: center; justify-content: center; gap: 0;
  padding: 12px 20px; flex-shrink: 0;
  background: var(--md-sys-color-surface);
  border-bottom: 1px solid var(--md-sys-color-outline-variant);
}
.cs-node {
  display: flex; flex-direction: column; align-items: center; gap: 6px;
  flex-shrink: 0; transition: all 0.3s ease;
}
.cs-circle {
  width: 44px; height: 44px; border-radius: 50%;
  border: 2px solid var(--md-sys-color-outline-variant);
  display: flex; align-items: center; justify-content: center;
  font-size: 16px; color: var(--md-sys-color-on-surface-variant);
  background: var(--md-sys-color-surface);
  transition: all 0.4s var(--easing-smooth, ease);
}
.cs-node.done .cs-circle {
  background: var(--c); border-color: var(--c); color: #fff;
  box-shadow: 0 2px 12px color-mix(in srgb, var(--c) 40%, transparent);
}
.cs-node.active .cs-circle {
  border-color: var(--c); color: var(--c);
  animation: pulseRing 2s ease-in-out infinite;
}
.cs-label { text-align: center; }
.cs-name { font-size: 12px; font-weight: 600; display: block; color: var(--md-sys-color-on-surface); }
.cs-agent { font-size: 9px; color: var(--md-sys-color-on-surface-variant); }
.cs-node.done .cs-name { color: var(--c); }
.cs-node.active .cs-name { color: var(--c); }

.cs-connector {
  width: 48px; height: 3px;
  background: var(--md-sys-color-outline-variant);
  border-radius: 2px; margin: 0 4px;
  position: relative; flex-shrink: 0;
  transition: all 0.5s ease;
}
.cs-connector.active {
  background: linear-gradient(90deg, var(--c-from), var(--md-sys-color-outline-variant));
}
.cs-connector.partial {
  background: linear-gradient(90deg, var(--c-from), var(--c-from));
}
@keyframes pulseRing {
  0%, 100% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--c) 30%, transparent); }
  50% { box-shadow: 0 0 0 8px transparent; }
}
</style>
