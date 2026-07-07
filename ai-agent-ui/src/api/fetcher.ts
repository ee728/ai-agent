import { useSettingsStore } from '../stores/settingsStore'

const BASE_URL = (import.meta.env.VITE_API_BASE as string) || ''

/**
 * 统一 fetch 包装：
 * - 仅做 401 + no_api_key 检测
 * - 命中时派发 window 事件 `qunce:open-settings`，由 App 监听并打开 SettingsModal
 * - 不注入任何 header（key 在后端 settings.json 持久化）
 */
export async function apiFetch(input: string, init: RequestInit = {}): Promise<Response> {
  const url = input.startsWith('http') ? input : `${BASE_URL}${input}`
  const res = await fetch(url, init)

  if (res.status === 401) {
    try {
      const body = await res.clone().json()
      if (body?.detail?.error === 'no_api_key') {
        const settings = useSettingsStore()
        settings.onAuthRequired()
        window.dispatchEvent(new CustomEvent('qunce:open-settings'))
      }
    } catch {
      /* ignore parse errors */
    }
  }
  return res
}