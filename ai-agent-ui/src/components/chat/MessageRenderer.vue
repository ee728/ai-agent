<template>
  <div class="msg-renderer">
    <template v-for="(block, idx) in parsedBlocks" :key="idx">
      <!-- 标题 -->
      <div v-if="block.type === 'heading'" class="mr-heading" :class="'h' + block.level">
        {{ block.text }}
      </div>

      <!-- 带图标的要点 -->
      <div v-else-if="block.type === 'insight'" class="mr-insight" :class="block.mood">
        <span class="mr-i-icon">{{ block.icon }}</span>
        <span class="mr-i-text">{{ block.text }}</span>
      </div>

      <!-- 任务标记行 -->
      <div v-else-if="block.type === 'task'" class="mr-task" :class="block.priority">
        <span class="mr-tag" :class="block.priority">{{ block.label }}</span>
        <span class="mr-t-text">{{ block.text }}</span>
      </div>

      <!-- 列表项 -->
      <div v-else-if="block.type === 'list'" class="mr-list-item">
        <span class="mr-bullet">•</span>
        <span>{{ block.text }}</span>
      </div>

      <!-- 代码块 -->
      <div v-else-if="block.type === 'code'" class="mr-code-block">
        <div class="mr-code-header">
          <span>{{ block.lang || 'code' }}</span>
          <button class="mr-copy-btn" @click="copyText(block.text)" title="复制">
            <i class="fas fa-copy"></i>
          </button>
        </div>
        <pre><code>{{ block.text }}</code></pre>
      </div>

      <!-- 分割线 -->
      <div v-else-if="block.type === 'divider'" class="mr-divider"></div>

      <!-- 普通段落 -->
      <p v-else class="mr-para">{{ block.text }}</p>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  content: string
}>()

interface ParsedBlock {
  type: 'heading' | 'insight' | 'task' | 'list' | 'code' | 'divider' | 'para'
  text: string
  level?: number
  icon?: string
  mood?: string
  priority?: string
  label?: string
  lang?: string
}

// 视觉强化图标库
const VISUAL_ICONS: Record<string, string> = {
  '目标': '🎯', '核心': '💎', '功能': '⚙️', '需求': '📋',
  '技术': '🔧', '方案': '🏗️', '架构': '🏛️', '设计': '🎨',
  '接口': '🔌', '数据': '🗄️', '性能': '⚡', '安全': '🔒',
  '测试': '🧪', '质量': '✅', '风险': '⚠️', '问题': '🔍',
  '依赖': '🔗', '部署': '🚀', '监控': '📊', '文档': '📝',
  '建议': '💡', '注意': '⚠️', '示例': '📎', '步骤': '📌',
  '总结': '📋', '结论': '✅', '规划': '🗺️',
}

function pickIcon(text: string): string {
  for (const [kw, icon] of Object.entries(VISUAL_ICONS)) {
    if (text.includes(kw)) return icon
  }
  return '📌'
}

const parsedBlocks = computed<ParsedBlock[]>(() => {
  const raw = props.content || ''
  const blocks: ParsedBlock[] = []

  // 先去除 <!--think--> 块
  const cleaned = raw.replace(/<!--think-->[\s\S]*?<!--\/think-->/g, '').trim()
  if (!cleaned) {
    blocks.push({ type: 'para', text: '(思考中…)' })
    return blocks
  }

  // 分割行
  const lines = cleaned.split('\n')
  let codeBuf: string[] = []
  let codeLang = ''
  let inCode = false

  function flushCode() {
    if (codeBuf.length > 0) {
      blocks.push({ type: 'code', text: codeBuf.join('\n'), lang: codeLang })
      codeBuf = []
      codeLang = ''
    }
    inCode = false
  }

  for (const rawLine of lines) {
    const trimLine = rawLine.trim()
    // 空行
    if (!trimLine) {
      flushCode()
      if (blocks.length > 0 && blocks[blocks.length - 1].type !== 'divider') {
        // 跳过连续空行
      }
      continue
    }

    // 代码块
    if (trimLine.startsWith('```')) {
      if (inCode) {
        flushCode()
      } else {
        flushCode()
        inCode = true
        codeLang = trimLine.slice(3).trim()
      }
      continue
    }
    if (inCode) {
      codeBuf.push(rawLine)
      continue
    }

    // Markdown heading
    const hMatch = trimLine.match(/^#{1,3}\s+(.+)/)
    if (hMatch) {
      const level = trimLine.startsWith('###') ? 3 : trimLine.startsWith('##') ? 2 : 1
      blocks.push({ type: 'heading', text: hMatch[1].replace(/\*\*/g, ''), level })
      continue
    }

    // 分隔线
    if (/^[-–—]{3,}$/.test(trimLine)) {
      blocks.push({ type: 'divider', text: '' })
      continue
    }

    // 列表
    if (/^[\-\*]\s/.test(trimLine)) {
      blocks.push({ type: 'list', text: trimLine.replace(/^[\-\*]\s*/, '').replace(/\*\*/g, '') })
      continue
    }
    if (/^\d+[\.\)]\s/.test(trimLine)) {
      blocks.push({ type: 'list', text: trimLine.replace(/^\d+[\.\)]\s*/, '').replace(/\*\*/g, '') })
      continue
    }

    // 任务标记行 (带 [P0]/[P1]/[P2] 或 FP-xxx)
    const taskMatch = trimLine.match(/^.*?\[P([012])\]\s*(.+)/)
    if (taskMatch) {
      const prio = 'p' + taskMatch[1]
      blocks.push({
        type: 'task',
        text: taskMatch[2].replace(/\*\*/g, '').replace(/^FP[\-\s]*\d+\**\s*/, '').trim(),
        priority: prio,
        label: { p0: 'P0 核心', p1: 'P1 重要', p2: 'P2 增强' }[prio] || 'P' + taskMatch[1],
      })
      continue
    }

    // FP-xxx 格式但没有 [Px] 标记
    const fpMatch = trimLine.match(/^FP[\-\s]*(\d+)\**\s*(.+)/)
    if (fpMatch) {
      blocks.push({
        type: 'task',
        text: fpMatch[2].replace(/\*\*/g, '').trim(),
        priority: 'p2',
        label: 'FP-' + fpMatch[1],
      })
      continue
    }

    // AC-xxx 验收标准格式
    const acMatch = trimLine.match(/^AC[\-\s]*(\d+)\**\s*(.+)/)
    if (acMatch) {
      blocks.push({
        type: 'insight',
        text: acMatch[2].replace(/\*\*/g, '').trim(),
        icon: '✅',
        mood: 'success',
      })
      continue
    }

    // Emoji + 文字开头 → 高亮洞察卡片
    const emojiMatch = trimLine.match(/^([📌✅⚠🔍🎯📋🔴🟠🟡📦📊📎🎉💡🔧🔒⚡🧪🏗️🎨🗺️📝🚀💎⚙️🏛️🔌🗄️📋🔗])[\s️]*(.+)/)
    if (emojiMatch && trimLine.length > 8) {
      blocks.push({
        type: 'insight',
        icon: emojiMatch[1],
        text: emojiMatch[2].replace(/\*\*/g, '').trim(),
        mood: 'info',
      })
      continue
    }

    // 有 **粗体** 标记的行 → 关键点
    if (/\*\*[^*]+\*\*/.test(trimLine)) {
      const icon = pickIcon(trimLine)
      blocks.push({
        type: 'insight',
        icon,
        text: trimLine.replace(/\*\*/g, ''),
        mood: 'key',
      })
      continue
    }

    // 普通段落
    blocks.push({ type: 'para', text: trimLine })
  }
  flushCode()

  // 如果全为空，返回空状态
  if (!blocks.length) {
    blocks.push({ type: 'para', text: cleaned.slice(0, 300) })
  }

  return blocks
})

function copyText(text: string) {
  navigator.clipboard?.writeText(text).catch(() => {})
}
</script>

<style scoped>
.msg-renderer {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

/* 标题 */
.mr-heading {
  font-weight: 700;
  color: var(--md-sys-color-on-surface);
  margin: 4px 0 2px;
  padding-bottom: 4px;
  border-bottom: 2px solid var(--md-sys-color-outline-variant);
}
.mr-heading.h1 { font-size: 18px; color: var(--md-sys-color-primary); }
.mr-heading.h2 { font-size: 16px; }
.mr-heading.h3 { font-size: 14px; border-bottom: none; }

/* 洞察卡片 */
.mr-insight {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 10px;
  font-size: 13px;
  line-height: 1.6;
  border-left: 4px solid var(--md-sys-color-outline-variant);
  background: var(--md-sys-color-surface-container);
  transition: all .15s;
}
.mr-insight:hover {
  background: var(--md-sys-color-surface-container-highest);
  transform: translateX(2px);
}
.mr-insight.key {
  border-left-color: #3b82f6;
  background: linear-gradient(135deg, #eff6ff, #eef2ff);
}
.mr-insight.info {
  border-left-color: #8b5cf6;
  background: linear-gradient(135deg, #faf5ff, #f5f3ff);
}
.mr-insight.success {
  border-left-color: #22c55e;
  background: linear-gradient(135deg, #f0fdf4, #ecfdf5);
}
.mr-i-icon { flex-shrink: 0; font-size: 15px; margin-top: 1px; }
.mr-i-text { flex: 1; color: var(--md-sys-color-on-surface); }

/* 任务标记 */
.mr-task {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.5;
}
.mr-task.p0 { background: #fef2f2; }
.mr-task.p1 { background: #fff7ed; }
.mr-task.p2 { background: #f0fdf4; }
.mr-tag {
  font-size: 10px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 5px;
  flex-shrink: 0;
  white-space: nowrap;
}
.mr-task.p0 .mr-tag { background: #fee2e2; color: #dc2626; }
.mr-task.p1 .mr-tag { background: #ffedd5; color: #ea580c; }
.mr-task.p2 .mr-tag { background: #dcfce7; color: #16a34a; }
.mr-t-text { color: var(--md-sys-color-on-surface); }

/* 列表 */
.mr-list-item {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding: 2px 4px 2px 8px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--md-sys-color-on-surface-variant);
}
.mr-bullet {
  color: var(--md-sys-color-primary);
  flex-shrink: 0;
  font-weight: 700;
}

/* 代码块 */
.mr-code-block {
  border-radius: 10px;
  overflow: hidden;
  background: #1e1e2e;
  border: 1px solid #2e2e3e;
  margin: 4px 0;
}
.mr-code-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 12px;
  background: #181825;
  font-size: 11px;
  color: #a6adc8;
}
.mr-copy-btn {
  background: none;
  border: none;
  color: #a6adc8;
  cursor: pointer;
  font-size: 12px;
  padding: 2px 6px;
  border-radius: 4px;
  transition: all .15s;
}
.mr-copy-btn:hover { background: #313244; color: #cdd6f4; }
.mr-code-block pre {
  margin: 0;
  padding: 12px 14px;
  font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
  font-size: 12px;
  line-height: 1.55;
  color: #cdd6f4;
  overflow-x: auto;
  white-space: pre-wrap;
  word-break: break-word;
}

/* 分割线 */
.mr-divider {
  height: 1px;
  background: var(--md-sys-color-outline-variant);
  margin: 4px 0;
  opacity: .5;
}

/* 普通段落 */
.mr-para {
  margin: 0;
  font-size: 14px;
  line-height: 1.65;
  color: var(--md-sys-color-on-surface);
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
