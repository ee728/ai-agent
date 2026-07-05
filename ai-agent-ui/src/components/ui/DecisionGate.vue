<template>
  <div class="decision-overlay" v-if="visible">
    <div class="decision-modal">
      <div class="dg-header">
        <div class="dg-icon">🔍</div>
        <div>
          <h2>讨论完成 · 请审核结论</h2>
          <p>以下 {{ items.length }} 条结论需要你确认，确认后将生成最终交付包</p>
        </div>
        <button class="dg-close" @click="$emit('close')"><i class="fas fa-times"></i></button>
      </div>

      <div class="dg-body">
        <div v-for="(item, i) in items" :key="i" :class="['dg-item', item.status]">
          <div class="dg-item-left">
            <span class="dg-badge" :style="{ background: item.color }">{{ item.agent }}</span>
            <span class="dg-text">{{ item.text }}</span>
          </div>
          <div class="dg-item-actions">
            <button
              :class="['dg-btn', 'approve', { active: item.status === 'approved' }]"
              @click="toggleItem(i, 'approved')"
              :disabled="submitted"
            >
              <i :class="item.status === 'approved' ? 'fas fa-check-circle' : 'far fa-circle'"></i>
              确认
            </button>
            <button
              :class="['dg-btn', 'reject', { active: item.status === 'rejected' }]"
              @click="toggleItem(i, 'rejected')"
              :disabled="submitted"
            >
              <i :class="item.status === 'rejected' ? 'fas fa-times-circle' : 'far fa-circle'"></i>
              驳回
            </button>
          </div>
        </div>
      </div>

      <div class="dg-footer">
        <div class="dg-stats">
          <span class="dg-stat approved">✅ {{ approvedCount }} 已确认</span>
          <span class="dg-stat rejected">❌ {{ rejectedCount }} 已驳回</span>
          <span class="dg-stat pending">⏳ {{ pendingCount }} 待审核</span>
        </div>
        <div class="dg-footer-actions">
          <button class="dg-submit" @click="submitAll" :disabled="submitted || pendingCount > 0">
            <i class="fas fa-check"></i> 确认全部并生成交付包
          </button>
          <button class="dg-skip" @click="$emit('close')" v-if="!submitted">
            稍后再说
          </button>
        </div>
      </div>

      <div v-if="submitted" class="dg-confirmed">
        <div class="dg-confirmed-icon">✅</div>
        <h3>审核完成！</h3>
        <p>已确认 {{ approvedCount }} 条结论，驳回 {{ rejectedCount }} 条</p>
        <button class="dg-submit" @click="$emit('go-results')">
          <i class="fas fa-clipboard-check"></i> 查看交付包
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'

interface GateItem {
  text: string
  agent: string
  color: string
  status: 'pending' | 'approved' | 'rejected'
}

const props = defineProps<{
  visible: boolean
  items: GateItem[]
}>()

const emit = defineEmits<{
  (e: 'close'): void
  (e: 'submit', approved: GateItem[], rejected: GateItem[]): void
  (e: 'go-results'): void
}>()

const submitted = ref(false)
const localItems = ref<GateItem[]>([])

// Init from props when visible becomes true
import { watch } from 'vue'
watch(() => props.visible, (v) => {
  if (v) {
    localItems.value = props.items.map(item => ({ ...item, status: 'pending' as const }))
    submitted.value = false
  }
})

const approvedCount = computed(() => localItems.value.filter(i => i.status === 'approved').length)
const rejectedCount = computed(() => localItems.value.filter(i => i.status === 'rejected').length)
const pendingCount = computed(() => localItems.value.filter(i => i.status === 'pending').length)

function toggleItem(index: number, status: 'approved' | 'rejected') {
  localItems.value[index].status = localItems.value[index].status === status ? 'pending' : status
}

function submitAll() {
  submitted.value = true
  emit('submit',
    localItems.value.filter(i => i.status === 'approved'),
    localItems.value.filter(i => i.status === 'rejected')
  )
}
</script>

<style scoped>
.decision-overlay {
  position: fixed; inset: 0; background: rgba(0,0,0,0.4);
  display: flex; align-items: center; justify-content: center;
  z-index: 100; backdrop-filter: blur(4px);
  animation: fadeIn 0.3s ease;
}
.decision-modal {
  width: 640px; max-height: 80vh; background: var(--md-sys-color-surface);
  border-radius: 20px; box-shadow: var(--md-sys-elevation-3);
  display: flex; flex-direction: column; overflow: hidden;
  animation: slideUp 0.35s var(--easing-smooth, ease);
}
.dg-header {
  display: flex; align-items: flex-start; gap: 14px;
  padding: 24px 24px 16px; border-bottom: 1px solid var(--md-sys-color-outline-variant);
}
.dg-icon { font-size: 36px; }
.dg-header h2 { font-size: 18px; margin: 0 0 4px; color: var(--md-sys-color-on-surface); }
.dg-header p { font-size: 13px; color: var(--md-sys-color-on-surface-variant); margin: 0; }
.dg-close {
  margin-left: auto; background: none; border: none; cursor: pointer;
  font-size: 16px; color: var(--md-sys-color-on-surface-variant);
  padding: 4px 8px; border-radius: 6px;
}
.dg-close:hover { background: var(--md-sys-color-surface-container-highest); }
.dg-body {
  flex: 1; overflow-y: auto; padding: 16px 24px;
  display: flex; flex-direction: column; gap: 8px;
}
.dg-item {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 14px; border-radius: 12px; gap: 12px;
  background: var(--md-sys-color-surface-container);
  border: 1px solid var(--md-sys-color-outline-variant);
  transition: all 0.2s;
}
.dg-item.approved { border-color: #22c55e; background: #f0fdf4; }
.dg-item.rejected { border-color: #ef4444; background: #fef2f2; }
.dg-item-left { display: flex; align-items: flex-start; gap: 8px; flex: 1; min-width: 0; }
.dg-badge {
  padding: 2px 8px; border-radius: 6px; font-size: 10px; color: #fff;
  white-space: nowrap; flex-shrink: 0; font-weight: 600;
}
.dg-text { font-size: 13px; color: var(--md-sys-color-on-surface); line-height: 1.4; }
.dg-item-actions { display: flex; gap: 4px; flex-shrink: 0; }
.dg-btn {
  padding: 4px 10px; border-radius: 8px; border: 1px solid var(--md-sys-color-outline-variant);
  background: var(--md-sys-color-surface); cursor: pointer;
  font-size: 11px; display: flex; align-items: center; gap: 4px;
  color: var(--md-sys-color-on-surface-variant); transition: all 0.15s;
}
.dg-btn:disabled { opacity: 0.4; cursor: default; }
.dg-btn.approve.active { background: #f0fdf4; border-color: #22c55e; color: #16a34a; }
.dg-btn.reject.active { background: #fef2f2; border-color: #ef4444; color: #dc2626; }
.dg-footer {
  padding: 16px 24px; border-top: 1px solid var(--md-sys-color-outline-variant);
  display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;
}
.dg-stats { display: flex; gap: 12px; font-size: 12px; }
.dg-stat { font-weight: 500; }
.dg-stat.approved { color: #16a34a; } .dg-stat.rejected { color: #dc2626; } .dg-stat.pending { color: var(--md-sys-color-on-surface-variant); }
.dg-footer-actions { display: flex; gap: 8px; }
.dg-submit {
  padding: 10px 24px; border: none; border-radius: 14px; cursor: pointer;
  background: #ff6b6b; color: #fff; font-weight: 600; font-size: 14px;
  display: flex; align-items: center; gap: 6px;
}
.dg-submit:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(255,107,107,.35); }
.dg-submit:disabled { opacity: 0.4; cursor: default; }
.dg-skip { padding: 8px 16px; border: 1px solid var(--md-sys-color-outline-variant); border-radius: 14px; cursor: pointer; background: var(--md-sys-color-surface); font-size: 13px; color: var(--md-sys-color-on-surface-variant); }
.dg-confirmed { text-align: center; padding: 32px 24px; }
.dg-confirmed-icon { font-size: 48px; margin-bottom: 12px; }
.dg-confirmed h3 { font-size: 20px; margin: 0 0 8px; color: var(--md-sys-color-on-surface); }
.dg-confirmed p { font-size: 14px; color: var(--md-sys-color-on-surface-variant); margin-bottom: 20px; }
@keyframes fadeIn { from { opacity: 0 } to { opacity: 1 } }
@keyframes slideUp { from { opacity: 0; transform: translateY(20px) } to { opacity: 1; transform: translateY(0) } }
</style>
