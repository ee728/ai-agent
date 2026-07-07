import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

const BASE_URL = (import.meta.env.VITE_API_BASE as string) || ''

export interface LLMSettingsResponse {
  api_key_masked: string
  base_url: string
  model: string
  configured: boolean
}

export interface SettingsDraft {
  api_key?: string
  base_url?: string
  model?: string
}

async function fetchSettings(): Promise<LLMSettingsResponse> {
  const res = await fetch(`${BASE_URL}/api/v1/settings/llm`)
  if (!res.ok) throw new Error(`Failed to load settings: HTTP ${res.status}`)
  return res.json()
}

async function postSettings(draft: SettingsDraft): Promise<LLMSettingsResponse> {
  const res = await fetch(`${BASE_URL}/api/v1/settings/llm`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(draft),
  })
  if (!res.ok) throw new Error(`Failed to save settings: HTTP ${res.status}`)
  return res.json()
}

export const useSettingsStore = defineStore('settings', () => {
  const apiKeyMasked = ref('')
  const baseUrl = ref('https://api.deepseek.com/v1')
  const model = ref('deepseek-chat')
  const configured = ref(false)
  const loaded = ref(false)
  const loading = ref(false)
  const saving = ref(false)
  const lastError = ref<string | null>(null)

  const isConfigured = computed(() => configured.value)

  async function load() {
    if (loading.value) return
    loading.value = true
    lastError.value = null
    try {
      const data = await fetchSettings()
      apiKeyMasked.value = data.api_key_masked
      baseUrl.value = data.base_url
      model.value = data.model
      configured.value = data.configured
      loaded.value = true
    } catch (e: any) {
      lastError.value = e?.message || String(e)
    } finally {
      loading.value = false
    }
  }

  async function save(draft: SettingsDraft) {
    if (saving.value) return
    saving.value = true
    lastError.value = null
    try {
      const data = await postSettings(draft)
      apiKeyMasked.value = data.api_key_masked
      baseUrl.value = data.base_url
      model.value = data.model
      configured.value = data.configured
    } catch (e: any) {
      lastError.value = e?.message || String(e)
      throw e
    } finally {
      saving.value = false
    }
  }

  async function clearKey() {
    await save({ api_key: '' })
  }

  // 401 拦截回调：当后端返 no_api_key 时，由 apiFetch 派发的事件触发
  function onAuthRequired() {
    configured.value = false
  }

  return {
    apiKeyMasked,
    baseUrl,
    model,
    configured,
    loaded,
    loading,
    saving,
    lastError,
    isConfigured,
    load,
    save,
    clearKey,
    onAuthRequired,
  }
})