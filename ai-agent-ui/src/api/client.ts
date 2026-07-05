/**
 * API客户端 - HTTP + SSE
 */
import type { AgentRole, ProjectContext, Correction } from '../types'

const BASE_URL = import.meta.env.VITE_API_BASE || ''

// ===== 项目 =====
export async function createProject(name: string, requirement: string, domain = 'ethercat') {
  const res = await fetch(`${BASE_URL}/api/v1/project/create`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, requirement, domain }),
  })
  return res.json()
}

export async function getProject(projectId: string): Promise<ProjectContext> {
  const res = await fetch(`${BASE_URL}/api/v1/project/${projectId}`)
  return res.json()
}

export async function getProjectContext(projectId: string) {
  const res = await fetch(`${BASE_URL}/api/v1/context/${projectId}`)
  return res.json()
}

export async function confirmConclusion(projectId: string, conclusionId: string) {
  const res = await fetch(`${BASE_URL}/api/v1/context/${projectId}/conclusion/confirm?conclusion_id=${conclusionId}`, {
    method: 'POST',
  })
  return res.json()
}

// ===== 导出 =====
export function getExportUrl(projectId: string, format: 'html' | 'xlsx' | 'md') {
  return `${BASE_URL}/api/v1/export/${projectId}/${format}`
}

// ===== SSE流式（1对1聊天） =====
export async function streamChat(
  projectId: string,
  agentRole: AgentRole,
  message: string,
  onEvent: (event: string, data: any) => void,
  onError: (err: Event) => void,
) {
  const sendRes = await fetch(`${BASE_URL}/api/v1/chat/send`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ project_id: projectId, agent_role: agentRole, message, mode: 'one-on-one' }),
  })
  if (!sendRes.ok) throw new Error(`HTTP ${sendRes.status}`)
  const { stream_url } = await sendRes.json()

  let abortController = new AbortController()
  fetch(`${BASE_URL}${stream_url}`, { signal: abortController.signal })
    .then(async response => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`)
      const reader = response.body?.getReader()
      if (!reader) return
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        let currentEvent = ''
        for (const line of lines) {
          if (line.startsWith('event: ')) {
            currentEvent = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              onEvent(currentEvent, data)
            } catch { /* skip */ }
          }
        }
      }
    }).catch(err => {
      if (err.name !== 'AbortError') onError(err)
    })

  return () => abortController.abort()
}

// ===== SSE流式（群聊） =====
export function streamGroupChat(
  projectId: string,
  onEvent: (event: string, data: any) => void,
  onError: (err: Event) => void,
) {
  const url = `${BASE_URL}/api/v1/group/start`
  return _sseConnect(url, { project_id: projectId }, onEvent, onError)
}

export function streamGroupCorrect(
  projectId: string,
  corrections: Correction[],
  onEvent: (event: string, data: any) => void,
  onError: (err: Event) => void,
) {
  const url = `${BASE_URL}/api/v1/group/correct`
  return _sseConnect(url, { project_id: projectId, corrections }, onEvent, onError)
}

function _sseConnect(
  url: string,
  body: any,
  onEvent: (event: string, data: any) => void,
  onError: (err: Event) => void,
) {
  let abortController = new AbortController()

  fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: abortController.signal,
  }).then(async response => {
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const reader = response.body?.getReader()
    if (!reader) return
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      let currentEvent = ''
      for (const line of lines) {
        if (line.startsWith('event: ')) {
          currentEvent = line.slice(7).trim()
        } else if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            onEvent(currentEvent, data)
          } catch { /* skip */ }
        }
      }
    }
  }).catch(err => {
    if (err.name !== 'AbortError') onError(err)
  })

  return () => abortController.abort()
}
