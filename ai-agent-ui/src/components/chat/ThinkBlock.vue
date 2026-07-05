<template>
  <div v-if="hasThink" class="think-block">
    <span class="think-toggle" @click="expanded=!expanded">
      <i :class="expanded?'fas fa-chevron-up':'fas fa-chevron-down'"></i>
      {{ expanded ? '隐藏分析' : '查看分析过程' }}
    </span>
    <div v-if="expanded" class="think-content">{{ thinkText }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'

const props = defineProps<{ content: string }>()
const expanded = ref(false)

const hasThink = computed(() => /<!--think-->/.test(props.content))
const thinkText = computed(() => {
  const m = props.content.match(/<!--think-->([\s\S]*?)<!--\/think-->/)
  return m ? m[1].trim() : ''
})
</script>

<style scoped>
.think-block { margin: 4px 0; }
.think-toggle { font-size: 11px; color: var(--md-sys-color-on-surface-variant); cursor: pointer; padding: 2px 6px; border-radius: 4px; display: inline-flex; align-items: center; gap: 4px; }
.think-toggle:hover { background: var(--md-sys-color-surface-container-highest); }
.think-content { margin-top: 4px; padding: 8px 12px; background: var(--md-sys-color-surface-container); border-radius: 8px; font-size: 11px; line-height: 1.5; color: var(--md-sys-color-on-surface-variant); max-height: 260px; overflow-y: auto; white-space: pre-wrap; font-family: monospace; }
</style>
