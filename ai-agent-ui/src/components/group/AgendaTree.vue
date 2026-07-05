<template>
  <div class="agenda-tree" v-if="categories.length > 0">
    <div class="at-header">
      <h3><i class="fas fa-list-tree"></i> 议程总表</h3>
      <span class="at-progress">{{ resolvedCount }}/{{ totalTopics }}</span>
    </div>

    <div class="at-categories">
      <div v-for="(cat, ci) in categories" :key="ci" class="at-category"
        :class="{ active: activeCatIdx === ci, done: catTopicsDone(ci) === cat.topics.length }">
        <!-- 类别头 -->
        <div class="atc-header" @click="toggleCat(ci)">
          <div class="atc-arrow">
            <i :class="expandedCats.includes(ci) ? 'fas fa-chevron-down' : 'fas fa-chevron-right'"></i>
          </div>
          <div class="atc-info">
            <span class="atc-name">{{ cat.name }}</span>
            <span class="atc-count">{{ catTopicsDone(ci) }}/{{ cat.topics.length }}</span>
          </div>
          <!-- 类别进度微条 -->
          <div class="atc-bar">
            <div class="atc-bar-fill" :style="{ width: catPct(ci) + '%' }"></div>
          </div>
        </div>

        <!-- 议题列表 -->
        <div v-if="expandedCats.includes(ci)" class="at-topics">
          <div
            v-for="(topic, ti) in cat.topics"
            :key="ti"
            :class="['att-item', {
              active: activeTopicIdx?.cat === ci && activeTopicIdx?.topic === ti,
              resolved: topic.status === 'resolved',
            }]"
            :style="{ '--c': getTopicColor(ci, ti) }"
          >
            <div class="att-status">
              <i v-if="topic.status === 'resolved'" class="fas fa-check-circle"></i>
              <div v-else-if="activeTopicIdx?.cat === ci && activeTopicIdx?.topic === ti" class="att-spinner"></div>
              <div v-else class="att-dot"></div>
            </div>
            <span class="att-name">{{ topic.name }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'

export interface TopicItem {
  name: string
  status: 'pending' | 'active' | 'resolved'
}

export interface CategoryItem {
  name: string
  topics: TopicItem[]
}

const props = defineProps<{
  categories: CategoryItem[]
  activeTopicIdx: { cat: number; topic: number } | null
}>()

const expandedCats = ref<number[]>([0]) // 默认展开第一个类别
const resolvedTopics = ref<Set<string>>(new Set())

const totalTopics = computed(() =>
  props.categories.reduce((sum, c) => sum + c.topics.length, 0)
)

const resolvedCount = computed(() => resolvedTopics.value.size)

const activeCatIdx = computed(() => props.activeTopicIdx?.cat ?? -1)

function toggleCat(idx: number) {
  const pos = expandedCats.value.indexOf(idx)
  if (pos >= 0) expandedCats.value.splice(pos, 1)
  else expandedCats.value.push(idx)
}

function catTopicsDone(catIdx: number): number {
  const cat = props.categories[catIdx]
  if (!cat) return 0
  return cat.topics.filter(t => t.status === 'resolved').length
}

function catPct(catIdx: number): number {
  const cat = props.categories[catIdx]
  if (!cat || cat.topics.length === 0) return 0
  return Math.round(catTopicsDone(catIdx) / cat.topics.length * 100)
}

function getTopicColor(_catIdx: number, _topicIdx: number): string {
  const colors = ['#4A90D9', '#27AE60', '#E67E22', '#8E44AD']
  return colors[_catIdx % colors.length]
}

// 监听外部 resolved 更新
watch(() => props.categories, (cats) => {
  cats.forEach(c => {
    c.topics.forEach(t => {
      if (t.status === 'resolved') {
        resolvedTopics.value.add(t.name)
      }
    })
  })
}, { deep: true, immediate: true })

// 自动展开当前活跃类别
watch(activeCatIdx, (idx) => {
  if (idx >= 0 && !expandedCats.value.includes(idx)) {
    expandedCats.value.push(idx)
  }
})
</script>

<style scoped>
.agenda-tree {
  display: flex; flex-direction: column; height: 100%;
  background: var(--md-sys-color-surface-container, #fff);
  border-radius: var(--coze-radius-xl, 16px);
  border: 1px solid var(--md-sys-color-outline-variant, #e5e7eb);
  overflow: hidden;
}
.at-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 14px 16px; border-bottom: 1px solid var(--md-sys-color-outline-variant, #e5e7eb);
  flex-shrink: 0;
}
.at-header h3 {
  font-size: 14px; font-weight: 700; margin: 0;
  display: flex; align-items: center; gap: 8px;
  color: var(--md-sys-color-on-surface);
}
.at-progress {
  font-size: 12px; font-weight: 700;
  color: var(--brand-accent, #6366f1);
  background: color-mix(in srgb, var(--brand-accent, #6366f1) 10%, transparent);
  padding: 2px 10px; border-radius: 10px;
}

.at-categories {
  flex: 1; overflow-y: auto; padding: 8px;
}

/* 类别 */
.at-category {
  margin-bottom: 4px; border-radius: var(--coze-radius-lg, 12px);
  overflow: hidden; transition: all 0.2s ease;
}
.at-category.active {
  background: color-mix(in srgb, var(--brand-accent, #6366f1) 5%, transparent);
}
.atc-header {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 12px; cursor: pointer;
  transition: background 0.15s; border-radius: var(--coze-radius-lg, 12px);
}
.atc-header:hover { background: var(--md-sys-color-surface-container-highest); }
.atc-arrow {
  width: 18px; font-size: 10px; color: var(--md-sys-color-on-surface-variant);
  flex-shrink: 0; display: flex; justify-content: center;
}
.atc-info { flex: 1; min-width: 0; }
.atc-name { font-size: 13px; font-weight: 600; color: var(--md-sys-color-on-surface); display: block; }
.atc-count { font-size: 10px; color: var(--md-sys-color-on-surface-variant); }
.atc-bar {
  width: 48px; height: 3px; background: var(--md-sys-color-outline-variant);
  border-radius: 2px; overflow: hidden; flex-shrink: 0;
}
.atc-bar-fill {
  height: 100%; background: var(--brand-accent, #6366f1);
  border-radius: 2px; transition: width 0.5s ease;
}

/* 议题 */
.at-topics {
  padding: 2px 4px 6px 28px;
  display: flex; flex-direction: column; gap: 2px;
}
.att-item {
  display: flex; align-items: center; gap: 8px;
  padding: 7px 10px; border-radius: var(--coze-radius-md, 8px);
  font-size: 12px; transition: all 0.2s ease;
}
.att-item:hover { background: var(--md-sys-color-surface-container-highest); }
.att-item.active {
  background: color-mix(in srgb, var(--c) 12%, transparent);
  font-weight: 600;
}
.att-item.resolved {
  opacity: 0.6;
}
.att-status {
  width: 18px; height: 18px; display: flex; align-items: center;
  justify-content: center; flex-shrink: 0;
}
.att-dot {
  width: 8px; height: 8px; border-radius: 50%;
  background: var(--md-sys-color-outline-variant);
}
.att-item.resolved .att-status { color: #22c55e; font-size: 14px; }
.att-item.active .att-status { color: var(--c); }
.att-spinner {
  width: 14px; height: 14px; border-radius: 50%;
  border: 2px solid var(--md-sys-color-outline-variant);
  border-top-color: var(--c);
  animation: spin 0.8s linear infinite;
}
.att-name { flex: 1; color: var(--md-sys-color-on-surface); line-height: 1.4; }

@keyframes spin { to { transform: rotate(360deg); } }
</style>
