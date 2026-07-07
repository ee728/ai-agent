<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { useSettingsStore } from '../../stores/settingsStore'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const settings = useSettingsStore()
const draft = ref({ apiKey: '', baseUrl: '', model: '' })
const showKey = ref(false)
const formError = ref<string | null>(null)

watch(() => props.open, async (v) => {
  if (v) {
    formError.value = null
    showKey.value = false
    if (!settings.loaded) await settings.load()
    draft.value = {
      apiKey: '',
      baseUrl: settings.baseUrl,
      model: settings.model,
    }
  }
}, { immediate: true })

async function onSave() {
  formError.value = null
  const payload: { api_key?: string; base_url?: string; model?: string } = {}
  if (draft.value.apiKey) payload.api_key = draft.value.apiKey
  if (draft.value.baseUrl && draft.value.baseUrl !== settings.baseUrl) payload.base_url = draft.value.baseUrl
  if (draft.value.model && draft.value.model !== settings.model) payload.model = draft.value.model
  try {
    await settings.save(payload)
    emit('close')
  } catch (e: any) {
    formError.value = settings.lastError || e?.message || '保存失败'
  }
}

async function onClearKey() {
  formError.value = null
  try {
    await settings.clearKey()
    emit('close')
  } catch (e: any) {
    formError.value = settings.lastError || e?.message || '清除失败'
  }
}

function onBackdrop() { emit('close') }
function onKeydown(e: KeyboardEvent) { if (e.key === 'Escape') emit('close') }
onMounted(() => settings.load())
</script>

<template>
  <Teleport to="body">
    <Transition name="fade">
      <div
        v-if="open"
        class="settings-mask"
        @click.self="onBackdrop"
        @keydown="onKeydown"
        tabindex="-1"
      >
        <div class="settings-card" role="dialog" aria-labelledby="settings-title">
          <header>
            <h2 id="settings-title">LLM 设置</h2>
            <p class="hint">兼容 OpenAI 协议的 API。配置保存在后端 <code>backend/data/settings.json</code>。</p>
          </header>

          <label class="field">
            <span class="lbl">Base URL</span>
            <input v-model="draft.baseUrl" type="text" placeholder="https://api.deepseek.com/v1" />
          </label>

          <label class="field">
            <span class="lbl">Model</span>
            <input v-model="draft.model" type="text" placeholder="deepseek-chat" />
          </label>

          <div class="field">
            <span class="lbl">API Key</span>
            <div class="key-row">
              <input
                v-model="draft.apiKey"
                :type="showKey ? 'text' : 'password'"
                :placeholder="settings.apiKeyMasked || 'sk-...'"
                autocomplete="off"
                spellcheck="false"
              />
              <button type="button" class="toggle-btn" @click="showKey = !showKey" :title="showKey ? '隐藏' : '显示'">
                <i :class="['fas', showKey ? 'fa-eye-slash' : 'fa-eye']"></i>
              </button>
            </div>
            <p class="sub" v-if="settings.apiKeyMasked">当前：<code>{{ settings.apiKeyMasked }}</code>（留空表示不修改）</p>
          </div>

          <p v-if="formError" class="err">{{ formError }}</p>

          <footer class="actions">
            <button class="btn-ghost danger" type="button" @click="onClearKey" :disabled="settings.saving || !settings.configured">
              清除 Key
            </button>
            <div class="spacer" />
            <button class="btn-ghost" type="button" @click="emit('close')">取消</button>
            <button class="btn-primary" type="button" @click="onSave" :disabled="settings.saving">
              {{ settings.saving ? '保存中...' : '保存' }}
            </button>
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.settings-mask {
  position: fixed; inset: 0;
  background: rgba(9, 9, 11, 0.5);
  backdrop-filter: blur(6px);
  -webkit-backdrop-filter: blur(6px);
  display: grid; place-items: center;
  z-index: 9999;
  font-family: inherit;
}
.settings-card {
  width: min(460px, 92vw);
  background: #ffffff;
  border: 1px solid #e4e4e7;
  border-radius: 12px;
  padding: 24px;
  display: flex; flex-direction: column; gap: 14px;
  box-shadow: 0 12px 48px rgba(0,0,0,0.12);
  color: #09090b;
}
header h2 { font-size: 18px; font-weight: 600; margin: 0 0 4px; }
header .hint { font-size: 13px; color: #52525b; margin: 0; }
header code { font-family: 'Geist Mono', 'JetBrains Mono', ui-monospace, monospace; font-size: 12px; background: #f4f4f5; padding: 1px 5px; border-radius: 4px; }
.field { display: flex; flex-direction: column; gap: 6px; }
.lbl { font-size: 12px; font-weight: 500; color: #52525b; }
.field input {
  padding: 9px 11px;
  border: 1px solid #e4e4e7;
  border-radius: 8px;
  font: inherit;
  font-size: 14px;
  background: #ffffff;
  color: #09090b;
  transition: border-color 0.12s ease;
}
.field input:focus { outline: none; border-color: #0066ff; box-shadow: 0 0 0 3px rgba(0, 102, 255, 0.12); }
.key-row { display: flex; gap: 6px; }
.key-row input { flex: 1; font-family: 'Geist Mono', 'JetBrains Mono', ui-monospace, monospace; font-size: 13px; }
.toggle-btn {
  padding: 0 10px;
  border: 1px solid #e4e4e7;
  border-radius: 8px;
  background: #ffffff;
  color: #52525b;
  cursor: pointer;
  transition: background 0.12s ease;
}
.toggle-btn:hover { background: #fafafa; color: #09090b; }
.sub { font-size: 12px; color: #71717a; margin: 2px 0 0; }
.sub code { font-family: 'Geist Mono', monospace; }
.err {
  font-size: 13px; color: #b91c1c;
  background: #fef2f2; border: 1px solid #fecaca;
  padding: 8px 10px; border-radius: 8px;
  margin: 0;
}
.actions { display: flex; gap: 8px; align-items: center; margin-top: 6px; }
.actions .spacer { flex: 1; }
.btn-ghost {
  background: transparent;
  border: 1px solid #e4e4e7;
  padding: 8px 12px;
  border-radius: 8px;
  color: #09090b;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  transition: background 0.12s ease;
}
.btn-ghost:hover:not(:disabled) { background: #fafafa; }
.btn-ghost:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-ghost.danger { color: #b91c1c; }
.btn-ghost.danger:hover:not(:disabled) { background: #fef2f2; }
.btn-primary {
  background: #0066ff;
  border: 1px solid #0066ff;
  padding: 8px 16px;
  border-radius: 8px;
  color: #ffffff;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  font-weight: 500;
  transition: background 0.12s ease;
}
.btn-primary:hover:not(:disabled) { background: #0052cc; }
.btn-primary:disabled { opacity: 0.6; cursor: not-allowed; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.15s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>