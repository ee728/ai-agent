<template>
  <div v-if="visible" class="modal-overlay" @click.self="$emit('close')">
    <div class="modal">
      <div class="modal-header">
        <h2><i class="fas fa-folder-plus"></i> 新建项目</h2>
        <p>输入需求，启动多智能体协同分析</p>
        <button class="modal-close" @click="$emit('close')"><i class="fas fa-times"></i></button>
      </div>

      <div class="modal-body">
        <label class="field-label">项目名称</label>
        <input v-model="projectName" placeholder="如：EtherCAT从站配置工具" class="modal-input" />

        <label class="field-label">业务领域</label>
        <select v-model="domain" class="modal-input">
          <option value="ethercat">EtherCAT 工业通信</option>
          <option value="profinet">Profinet 工业通信</option>
          <option value="rapidio">RapidIO 嵌入式互联</option>
          <option value="linux_plc">Linux PLC 系统</option>
          <option value="other">其他</option>
        </select>

        <label class="field-label">原始需求描述</label>
        <textarea v-model="requirement" placeholder="粘贴原始需求描述...
例如：开发一个EtherCAT从站耦合器的配置工具，支持在线扫描网络中的从站设备，配置PDO映射参数，实时监控通信状态..." class="modal-textarea" rows="6"></textarea>
      </div>

      <div class="modal-footer">
        <button class="btn-cancel" @click="$emit('close')">取消</button>
        <button class="btn-create" @click="handleCreate" :disabled="!projectName || !requirement || creating">
          <i :class="creating ? 'fas fa-spinner fa-spin' : 'fas fa-wand-magic-sparkles'"></i>
          {{ creating ? '创建中...' : '开始分析' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { createProject as apiCreateProject } from '../../api/client'
import { useProjectStore } from '../../stores/projectStore'

defineProps<{ visible: boolean }>()
const emit = defineEmits<{
  (e: 'close'): void
  (e: 'created', projectId: string): void
}>()

const projectStore = useProjectStore()
const projectName = ref('')
const domain = ref('ethercat')
const requirement = ref('')
const creating = ref(false)

async function handleCreate() {
  if (!projectName.value || !requirement.value) return
  creating.value = true
  try {
    const result = await apiCreateProject(projectName.value, requirement.value, domain.value)
    if (result.project_id) {
      projectStore.setProject({
        project_id: result.project_id,
        name: projectName.value,
        domain: domain.value,
        original_requirement: requirement.value,
        public_conclusions: [],
        round_summaries: [],
        corrections: [],
        project_memory: '',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      })
      emit('created', result.project_id)
    }
  } catch (e) {
    console.error('Project creation failed:', e)
  } finally {
    creating.value = false
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed; inset: 0; background: rgba(0,0,0,0.4);
  display: flex; align-items: center; justify-content: center;
  z-index: 100; backdrop-filter: blur(4px);
  animation: fadeIn 0.3s ease;
}
.modal {
  width: 560px; max-height: 85vh; background: var(--md-sys-color-surface);
  border-radius: 20px; box-shadow: var(--md-sys-elevation-3);
  display: flex; flex-direction: column; overflow: hidden;
  animation: slideUp 0.35s ease;
}
.modal-header {
  padding: 24px 24px 16px; border-bottom: 1px solid var(--md-sys-color-outline-variant);
  position: relative;
}
.modal-header h2 { font-size: 18px; margin: 0 0 4px; color: var(--md-sys-color-on-surface); display: flex; align-items: center; gap: 8px; }
.modal-header p { font-size: 13px; color: var(--md-sys-color-on-surface-variant); margin: 0; }
.modal-close {
  position: absolute; top: 12px; right: 12px;
  background: none; border: none; cursor: pointer;
  font-size: 16px; color: var(--md-sys-color-on-surface-variant);
  padding: 4px 8px; border-radius: 6px;
}
.modal-close:hover { background: var(--md-sys-color-surface-container-highest); }
.modal-body { padding: 16px 24px; display: flex; flex-direction: column; gap: 6px; flex: 1; overflow-y: auto; }
.field-label { font-size: 12px; font-weight: 600; color: var(--md-sys-color-on-surface); margin-top: 4px; }
.modal-input {
  width: 100%; padding: 10px 14px; border: 1px solid var(--md-sys-color-outline-variant);
  border-radius: 10px; font-size: 14px; font-family: inherit;
  background: var(--md-sys-color-surface-container);
  color: var(--md-sys-color-on-surface);
  transition: border-color 0.2s;
}
.modal-input:focus { outline: none; border-color: #ff6b6b; background: var(--md-sys-color-surface); }
.modal-textarea {
  width: 100%; padding: 10px 14px; border: 1px solid var(--md-sys-color-outline-variant);
  border-radius: 10px; font-size: 14px; font-family: inherit; resize: vertical;
  background: var(--md-sys-color-surface-container);
  color: var(--md-sys-color-on-surface);
}
.modal-textarea:focus { outline: none; border-color: #ff6b6b; background: var(--md-sys-color-surface); }
.modal-footer { padding: 16px 24px; border-top: 1px solid var(--md-sys-color-outline-variant); display: flex; justify-content: flex-end; gap: 10px; }
.btn-cancel {
  padding: 10px 20px; border: 1px solid var(--md-sys-color-outline-variant);
  border-radius: 12px; cursor: pointer; font-size: 14px;
  background: var(--md-sys-color-surface); color: var(--md-sys-color-on-surface-variant);
}
.btn-cancel:hover { background: var(--md-sys-color-surface-container-highest); }
.btn-create {
  padding: 10px 24px; border: none; border-radius: 12px; cursor: pointer;
  background: #ff6b6b; color: #fff; font-weight: 600; font-size: 14px;
  display: flex; align-items: center; gap: 6px;
  box-shadow: 0 2px 8px rgba(255,107,107,.25);
}
.btn-create:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 4px 16px rgba(255,107,107,.4); }
.btn-create:disabled { opacity: 0.4; cursor: not-allowed; }
@keyframes fadeIn { from { opacity: 0 } } @keyframes slideUp { from { opacity: 0; transform: translateY(20px) } }
</style>
