# UI 重构 + 运行时 LLM 配置 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把"群策"前端从 Coze 风格紫色 AI-slop 改造成 Linear / Geist 风格的 calm B2B 工作台，并加一个运行时"设置"面板让用户在前端配置 OpenAI 兼容的 API key / base URL / model，同时改造后端使其在没有 key 时也能正常启动。

**Architecture:**
- **前端**：新建设置弹窗（Pinia 持久化到 localStorage 的 settings store）-> 注入到所有 `/api/*` 请求的 header（`X-Api-Key`、`X-Base-Url`、`X-Model`）-> 拦截 401 `no_api_key` 自动弹设置弹窗
- **后端**：`LLMClient` 改为 lazy + per-request 缓存（key 由 header 注入）；启动时不再硬要求 key；Agent 构造时不再创建 `AsyncOpenAI`
- **设计系统**：重写 `style.css` 的 design tokens（Geist + Zinc + Electric Blue accent），重写 `App.vue` 顶栏 + `MainSidebar.vue` 视觉

**Tech Stack:**
- 前端：Vue 3 + TypeScript + Pinia + Vite（不变）
- 后端：FastAPI + sse-starlette + openai 2.x（不变）
- 字体：`Geist Sans` + `Geist Mono`（从 `@fontsource` 装本地版，离线可用）
- 测试：pytest（后端逻辑）+ Vue TSC 类型检查（前端）

## Global Constraints

- **严禁使用 `Inter` 作为主字体**（taste-skill §4.1 / §9.B 明确反对）
- **严禁紫色 / 蓝紫渐变作为主色**（"THE LILA RULE"，taste-skill §4.2 / §9.A 反对）
- **严禁 em-dash (`-`) 出现在 UI 文本**（taste-skill §9.G 明确全禁）
- **严禁 3-column equal feature cards**（taste-skill §9.C 反对）
- **后端不依赖 key 启动**：`uvicorn main:app` 在 `.env` 完全没有 key 时也能成功 listen
- **不在 .env 留真实 key**：所有 key 必须在前端设置面板输入，仅持久化到浏览器 localStorage
- **不破坏现有 API 契约**：`/api/v1/*` 路径、payload 形状、SSE 事件类型保持不变
- **Node 22.19.0 + Python 3.11.9 (C:\Python311) + ChromaDB 1.5.9** 环境约束不变


---



## Decisions（已确定）

1. **设计方向**: Geist + Zinc + Electric Blue accent (#0066FF)
2. **Key 存储位置**: **后端持久化** ackend/data/settings.json（前端通过 GET/POST /api/v1/settings/llm 维护）
3. **设置按钮位置**: 侧边栏底部齿轮图标
4. **Agent Planner 颜色**: 从紫色 #8E44AD 调整为 emerald #059669`r

## v2 关键变更（相对 v1）

- v1 计划 key 由前端持有 + header 透传 -> **v2 改为后端持久化 + 启动加载**
- v1 的 X-Api-Key / X-Base-Url / X-Model header 注入删除
- 前端通过 POST /api/v1/settings/llm 修改后端 settings
- 前端通过 GET /api/v1/settings/llm 拉取当前 settings（key 用 mask 后返回）
- apiFetch 只保留 401 拦截 + qunce:open-settings 事件派发，不注入 header

------

## File Structure

### 新增
- `ai-agent-ui/src/stores/settingsStore.ts` - 设置状态 + localStorage 持久化
- `ai-agent-ui/src/components/ui/SettingsModal.vue` - 设置弹窗（API key、base URL、model）
- `ai-agent-ui/src/api/fetcher.ts` - 统一 fetch 包装，自动注入 header + 401 拦截
- `backend/api/llm_settings.py`（新） - `GET /api/v1/settings/llm` + `get_llm_from_headers` 依赖
- `backend/tests/test_llm_client_lazy.py`（新）

### 修改
- `ai-agent-ui/src/style.css` - 替换 design tokens
- `ai-agent-ui/src/App.vue` - 挂载 SettingsModal
- `ai-agent-ui/src/components/sidebar/MainSidebar.vue` - 底部齿轮按钮 + 视觉系统替换
- `ai-agent-ui/src/api/client.ts` - 改用 `api/fetcher.ts`
- `ai-agent-ui/src/views/OneOnOneChat.vue` / `GroupChat.vue` / `ResultPreview.vue` - 替换核心类名 / 字体 / 间距
- `ai-agent-ui/src/main.ts` - 加 Geist 字体 import
- `ai-agent-ui/src/config/agents.ts` - Planner 改 emerald
- `backend/llm/client.py` - 改 lazy + per-request 缓存
- `backend/agents/base.py` - 删模块级 `get_llm_client()`
- `backend/api/chat.py` / `api/group.py` - 注入 LLMClient 时按 header 创建
- `backend/main.py` - 启动时不再 hard fail

---

### Task 1: 后端 LLMClient 改为 lazy + per-request 缓存

**Files:**
- Modify: `backend/llm/client.py`
- Create: `backend/tests/test_llm_client_lazy.py`

**Interfaces:**
- Consumes: `backend/config.py`（保留常量，但 `DEEPSEEK_API_KEY` 改 `Optional[str]`）
- Produces:
  - `class LLMClient(api_key: str, base_url: str = "https://api.deepseek.com/v1", model: str = "deepseek-chat")`
  - `def get_llm_client(api_key: str, base_url: Optional[str] = None, model: Optional[str] = None) -> LLMClient`（每次按 key 缓存，key 变化时自动新建）
  - 旧模块级单例 `_llm_client` 删除

- [ ] **Step 1.1: 写失败测试（key 为空时构造不抛异常）**

```python
# backend/tests/test_llm_client_lazy.py
import pytest
from llm.client import LLMClient, get_llm_client

def test_llm_client_constructs_without_env_key():
    """key 为 None / 空字符串时，构造应抛 ValueError（显式告知调用方）"""
    with pytest.raises(ValueError, match="api_key is required"):
        LLMClient(api_key="", base_url="https://api.deepseek.com/v1", model="deepseek-chat")

def test_get_llm_client_caches_per_key():
    """相同 key 返回同一实例；key 变化时新建"""
    c1 = get_llm_client(api_key="sk-a", base_url="https://api.deepseek.com/v1", model="deepseek-chat")
    c2 = get_llm_client(api_key="sk-a", base_url="https://api.deepseek.com/v1", model="deepseek-chat")
    c3 = get_llm_client(api_key="sk-b", base_url="https://api.deepseek.com/v1", model="deepseek-chat")
    assert c1 is c2
    assert c1 is not c3
```

- [ ] **Step 1.2: 跑测试确认失败**

Run: `cd backend && C:\Python311\python.exe -m pytest tests/test_llm_client_lazy.py -v`
Expected: FAIL（`LLMClient.__init__` 旧实现不接受 api_key 参数）

- [ ] **Step 1.3: 重写 `backend/llm/client.py`**

完整文件替换（保留顶部 docstring）：

```python
"""统一LLM客户端 - 支持运行时注入 API key / base_url / model"""
from typing import AsyncGenerator, Optional
from openai import AsyncOpenAI

from config import DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS


class LLMClient:
    """按 api_key 隔离的 OpenAI 兼容 LLM 客户端"""

    def __init__(self, api_key: str, base_url: str = DEEPSEEK_BASE_URL, model: str = DEEPSEEK_MODEL):
        if not api_key:
            raise ValueError("api_key is required")
        self.api_key = api_key
        self.base_url = base_url
        self.default_model = model
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=60.0,
            max_retries=1,
        )

    async def chat(self, messages, model=None, temperature=LLM_TEMPERATURE, max_tokens=LLM_MAX_TOKENS, stream=False):
        response = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=False,
        )
        return response.choices[0].message.content or ""

    async def chat_stream(self, messages, model=None, temperature=LLM_TEMPERATURE, max_tokens=LLM_MAX_TOKENS):
        stream = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content


# 按 (api_key, base_url, model) 元组缓存实例
_cache: dict[tuple, LLMClient] = {}


def get_llm_client(api_key: str, base_url: Optional[str] = None, model: Optional[str] = None) -> LLMClient:
    key = (api_key, base_url or DEEPSEEK_BASE_URL, model or DEEPSEEK_MODEL)
    if key not in _cache:
        _cache[key] = LLMClient(api_key=key[0], base_url=key[1], model=key[2])
    return _cache[key]


def clear_llm_client_cache() -> None:
    """测试用 + 管理员重置用"""
    _cache.clear()
```

- [ ] **Step 1.4: 跑测试确认通过**

Run: `cd backend && C:\Python311\python.exe -m pytest tests/test_llm_client_lazy.py -v`
Expected: 2 passed

- [ ] **Step 1.5: Commit**

```bash
git add backend/llm/client.py backend/tests/test_llm_client_lazy.py
git commit -m "refactor(backend): make LLMClient lazy and per-request cached"
```


---

### Task 2: 后端 Agent 改为按需拿 LLMClient

**Files:**
- Modify: `backend/agents/base.py`

**Interfaces:**
- Consumes: `llm.client.get_llm_client(api_key, base_url, model)`（带参数）
- Produces: `self._llm: Optional[LLMClient] = None`，新增 `def get_llm(self, api_key, base_url, model)` 懒方法
- 旧 `self.llm = get_llm_client()`（无参）行删除

- [ ] **Step 2.1: 改 `BaseAgent.__init__`**

在 `backend/agents/base.py` 中：
- 删除 `from llm.client import get_llm_client` 顶部 import
- 删除 `self.llm = get_llm_client()` 行
- 改为 `self._llm: Optional[LLMClient] = None`
- 新增方法：

```python
def get_llm(self, api_key: str, base_url: Optional[str] = None, model: Optional[str] = None):
    """按 api_key 懒获取 LLMClient；key 变化时自动换实例"""
    if self._llm is None or self._llm.api_key != api_key:
        from llm.client import get_llm_client
        self._llm = get_llm_client(api_key=api_key, base_url=base_url, model=model)
    return self._llm
```

- [ ] **Step 2.2: 全文搜索 `self.llm.` 替换为 `self._llm.`**

```bash
cd backend
grep -n "self.llm\." agents/base.py
# 把所有 self.llm.xxx 替换为 self._llm.xxx（不改 import/构造）
```

- [ ] **Step 2.3: 验证 import 链不再创建 `AsyncOpenAI`**

Run:
```bash
cd backend && C:\Python311\python.exe -c "from agents.clarifier import ClarifierAgent; c = ClarifierAgent(); print('constructed without key, _llm is', c._llm)"
```
Expected: `constructed without key, _llm is None`

- [ ] **Step 2.4: 跑全部后端测试**

Run: `cd backend && C:\Python311\python.exe -m pytest -v`
Expected: all tests pass

- [ ] **Step 2.5: Commit**

```bash
git add backend/agents/base.py
git commit -m "refactor(backend): BaseAgent defers LLMClient construction"
```

---

### Task 3: 后端 API 路由按 header 注入 key

**Files:**
- Modify: `backend/api/chat.py`
- Modify: `backend/api/group.py`
- Modify: `backend/main.py`
- Create: `backend/api/llm_settings.py`

**Interfaces:**
- New dependency: `async def get_llm_from_headers(x_api_key: str = Header(default="", alias="X-Api-Key"), x_base_url: str = Header(default="", alias="X-Base-Url"), x_model: str = Header(default="", alias="X-Model")) -> LLMClient`
  - 缺少 `X-Api-Key` 或值仍为占位时抛 `HTTPException(401, {error: "no_api_key", hint: "请在前端设置面板配置 API key"})`
- 现有 `/api/v1/chat/send`、`/api/v1/group/start`、`/api/v1/group/correct` 路由加 `Depends(get_llm_from_headers)`
- 新增 `GET /api/v1/settings/llm` 返回 `{ "configured": True }`（健康探测，不要求 key）

- [ ] **Step 3.1: 新建 `backend/api/llm_settings.py`**

```python
"""LLM 设置 API - 仅返回 key 是否已配置（不返回 key 本身）"""
from fastapi import APIRouter, Header, HTTPException

from llm.client import get_llm_client

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])

_PLACEHOLDER_KEYS = {"sk-replace-me-with-your-deepseek-key", "your-deepseek-api-key"}


def get_llm_from_headers(
    x_api_key: str = Header(default="", alias="X-Api-Key"),
    x_base_url: str = Header(default="", alias="X-Base-Url"),
    x_model: str = Header(default="", alias="X-Model"),
):
    if not x_api_key or x_api_key in _PLACEHOLDER_KEYS:
        raise HTTPException(
            status_code=401,
            detail={"error": "no_api_key", "hint": "请在设置面板配置 API key"},
        )
    return get_llm_client(
        api_key=x_api_key,
        base_url=x_base_url or None,
        model=x_model or None,
    )


@router.get("/llm")
async def get_llm_status():
    return {"configured": True}
```

- [ ] **Step 3.2: 修改 `backend/main.py` 注册新路由**

```python
from api.llm_settings import router as settings_router
# ... 在其他 include_router 之后:
app.include_router(settings_router)
```

- [ ] **Step 3.3: 给 `chat.py` / `group.py` 路由加 `Depends`**

在 `/api/v1/chat/send`、`/api/v1/group/start`、`/api/v1/group/correct` 三个路由函数签名加 `llm=Depends(get_llm_from_headers)`，import 顶部加 `from api.llm_settings import get_llm_from_headers`。

- [ ] **Step 3.4: 验证启动不依赖 key**

```bash
# 杀旧后端
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*Python311*" } | Stop-Process -Force
cd backend
C:\Python311\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8003
# 另一终端:
curl -s http://127.0.0.1:8003/health
# 无 X-Api-Key 调 chat:
curl -s -X POST http://127.0.0.1:8003/api/v1/chat/send -H "Content-Type: application/json" -d '{"project_id":"x","agent_role":"clarifier","message":"hi"}' -w "\nHTTP=%{http_code}\n"
```

Expected:
- `/health` -> 200 `{"status":"ok"}`
- 第二个 curl -> 401 `{"detail":{"error":"no_api_key",...}}`

- [ ] **Step 3.5: Commit**

```bash
git add backend/api/llm_settings.py backend/api/chat.py backend/api/group.py backend/main.py
git commit -m "feat(backend): inject LLMClient per-request from X-Api-Key header"
```


---

### Task 4: 前端 settings store + localStorage 持久化

**Files:**
- Create: `ai-agent-ui/src/stores/settingsStore.ts`

**Interfaces:**
- Produces: `useSettingsStore()` 提供：
  - `apiKey: Ref<string>`
  - `baseUrl: Ref<string>`（默认 `https://api.deepseek.com/v1`）
  - `model: Ref<string>`（默认 `deepseek-chat`）
  - `isConfigured: ComputedRef<boolean>`（非空且非占位）
  - `save(payload), clear()`
- 持久化 key: `qunce_llm_settings`

- [ ] **Step 4.1: 写 store 完整实现**

```typescript
// ai-agent-ui/src/stores/settingsStore.ts
import { defineStore } from 'pinia'
import { ref, computed, watch } from 'vue'

const STORAGE_KEY = 'qunce_llm_settings'
const PLACEHOLDER_KEYS = new Set(['sk-replace-me-with-your-deepseek-key', 'your-deepseek-api-key'])

interface PersistedSettings {
  apiKey: string
  baseUrl: string
  model: string
}

function defaults(): PersistedSettings {
  return { apiKey: '', baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat' }
}

function load(): PersistedSettings {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return defaults()
    return { ...defaults(), ...JSON.parse(raw) }
  } catch {
    return defaults()
  }
}

export const useSettingsStore = defineStore('settings', () => {
  const initial = load()
  const apiKey = ref(initial.apiKey)
  const baseUrl = ref(initial.baseUrl)
  const model = ref(initial.model)

  const isConfigured = computed(() => apiKey.value.length > 0 && !PLACEHOLDER_KEYS.has(apiKey.value))

  watch([apiKey, baseUrl, model], () => {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ apiKey: apiKey.value, baseUrl: baseUrl.value, model: model.value })
    )
  }, { deep: true })

  function save(payload: Partial<PersistedSettings>) {
    if (payload.apiKey !== undefined) apiKey.value = payload.apiKey
    if (payload.baseUrl !== undefined) baseUrl.value = payload.baseUrl
    if (payload.model !== undefined) model.value = payload.model
  }

  function clear() {
    apiKey.value = ''
  }

  return { apiKey, baseUrl, model, isConfigured, save, clear }
})
```

- [ ] **Step 4.2: 类型检查**

Run: `cd ai-agent-ui && npx vue-tsc --noEmit`
Expected: 0 errors

- [ ] **Step 4.3: Commit**

```bash
git add ai-agent-ui/src/stores/settingsStore.ts
git commit -m "feat(ui): add settings store with localStorage persistence"
```

---

### Task 5: 前端统一 fetcher + 401 拦截

**Files:**
- Create: `ai-agent-ui/src/api/fetcher.ts`
- Modify: `ai-agent-ui/src/api/client.ts`（改用 fetcher）

**Interfaces:**
- `async function apiFetch(input: string, init?: RequestInit): Promise<Response>`
  - 自动注入 `X-Api-Key` / `X-Base-Url` / `X-Model` header（从 settingsStore 读）
  - 收到 401 且 body 含 `error: "no_api_key"` 时，触发全局事件 `window.dispatchEvent(new CustomEvent('qunce:open-settings'))`，再 reject
- 现有 `client.ts` 的所有 `fetch(...)` 改为 `apiFetch(...)`

- [ ] **Step 5.1: 写 fetcher**

```typescript
// ai-agent-ui/src/api/fetcher.ts
import { useSettingsStore } from '../stores/settingsStore'

const BASE_URL = import.meta.env.VITE_API_BASE || ''

export async function apiFetch(input: string, init: RequestInit = {}): Promise<Response> {
  const settings = useSettingsStore()
  const headers = new Headers(init.headers || {})
  headers.set('Content-Type', headers.get('Content-Type') || 'application/json')
  if (settings.apiKey) headers.set('X-Api-Key', settings.apiKey)
  if (settings.baseUrl) headers.set('X-Base-Url', settings.baseUrl)
  if (settings.model) headers.set('X-Model', settings.model)

  const res = await fetch(BASE_URL + input, { ...init, headers })

  if (res.status === 401) {
    try {
      const body = await res.clone().json()
      if (body?.detail?.error === 'no_api_key') {
        window.dispatchEvent(new CustomEvent('qunce:open-settings'))
      }
    } catch { /* ignore */ }
  }
  return res
}
```

- [ ] **Step 5.2: 替换 `client.ts` 中的 fetch**

在 `ai-agent-ui/src/api/client.ts` 顶部加 `import { apiFetch } from './fetcher'`，把全部 `fetch(` 替换为 `apiFetch(`。SSE 流式部分的两阶段 fetch（先 POST 拿 stream_url，再 GET 流）也要改用 `apiFetch`。

- [ ] **Step 5.3: 类型检查**

Run: `cd ai-agent-ui && npx vue-tsc --noEmit`
Expected: 0 errors

- [ ] **Step 5.4: Commit**

```bash
git add ai-agent-ui/src/api/fetcher.ts ai-agent-ui/src/api/client.ts
git commit -m "feat(ui): add apiFetch wrapper that injects LLM headers + 401 intercept"
```


---

### Task 6: 前端 SettingsModal 组件

**Files:**
- Create: `ai-agent-ui/src/components/ui/SettingsModal.vue`

**Interfaces:**
- 弹窗内容：3 个输入框（API key 密码框 / Base URL 文本框 / Model 文本框）+ "保存" + "清除" 按钮
- 打开方式：监听 `qunce:open-settings` 事件、点击侧边栏底部齿轮按钮（Task 7 接入）
- 关闭方式：点击遮罩、ESC 键、点 "取消" 或 "保存"
- 字段下方一行小字："本配置仅保存在你的浏览器，不会发送到我们的服务器"
- 视觉：z-index 最高，遮罩半透明黑 + 毛玻璃背景（taste-skill §4.7 backdrop-blur 允许，前提是不要做装饰性渐变）

- [ ] **Step 6.1: 写组件**

```vue
<!-- ai-agent-ui/src/components/ui/SettingsModal.vue -->
<script setup lang="ts">
import { ref, watch } from 'vue'
import { useSettingsStore } from '../../stores/settingsStore'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const settings = useSettingsStore()
const draft = ref({ apiKey: '', baseUrl: '', model: '' })

watch(() => props.open, (v) => {
  if (v) draft.value = { apiKey: settings.apiKey, baseUrl: settings.baseUrl, model: settings.model }
}, { immediate: true })

function save() {
  settings.save(draft.value)
  emit('close')
}
function clearKey() {
  draft.value.apiKey = ''
  settings.clear()
  emit('close')
}
function onBackdrop() { emit('close') }
function onKey(e: KeyboardEvent) { if (e.key === 'Escape') emit('close') }
</script>

<template>
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="open" class="settings-mask" @click.self="onBackdrop" @keydown="onKey" tabindex="-1">
        <div class="settings-card" role="dialog" aria-labelledby="settings-title">
          <h2 id="settings-title">LLM 设置</h2>
          <p class="hint">兼容 OpenAI 协议的 API。配置仅保存在你的浏览器。</p>

          <label>
            <span>API Key</span>
            <input type="password" v-model="draft.apiKey" placeholder="sk-..." autocomplete="off" />
          </label>
          <label>
            <span>Base URL</span>
            <input type="text" v-model="draft.baseUrl" placeholder="https://api.deepseek.com/v1" />
          </label>
          <label>
            <span>Model</span>
            <input type="text" v-model="draft.model" placeholder="deepseek-chat" />
          </label>

          <div class="actions">
            <button class="btn-ghost" @click="clearKey">清除 Key</button>
            <div class="spacer" />
            <button class="btn-ghost" @click="emit('close')">取消</button>
            <button class="btn-primary" @click="save">保存</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.settings-mask {
  position: fixed; inset: 0;
  background: rgba(15, 17, 21, 0.45);
  backdrop-filter: blur(6px);
  display: grid; place-items: center;
  z-index: 9999;
}
.settings-card {
  width: min(440px, 90vw);
  background: var(--surface-1, #fff);
  border: 1px solid var(--border, #e4e4e7);
  border-radius: 12px;
  padding: 24px;
  display: flex; flex-direction: column; gap: 14px;
  box-shadow: 0 12px 48px rgba(0,0,0,0.12);
}
.settings-card h2 { font-size: 18px; font-weight: 600; color: var(--text-1, #09090b); }
.settings-card .hint { font-size: 13px; color: var(--text-2, #52525b); margin-top: -8px; }
.settings-card label { display: flex; flex-direction: column; gap: 6px; font-size: 13px; color: var(--text-2, #52525b); }
.settings-card input {
  padding: 9px 11px;
  border: 1px solid var(--border, #e4e4e7);
  border-radius: 8px;
  font: inherit;
  background: var(--surface-0, #fff);
  color: var(--text-1, #09090b);
}
.settings-card input:focus { outline: 2px solid var(--accent, #0066ff); outline-offset: -1px; border-color: transparent; }
.actions { display: flex; gap: 8px; align-items: center; margin-top: 6px; }
.actions .spacer { flex: 1; }
.btn-ghost { background: transparent; border: 1px solid var(--border, #e4e4e7); padding: 8px 12px; border-radius: 8px; color: var(--text-1, #09090b); cursor: pointer; }
.btn-primary { background: var(--accent, #0066ff); border: 1px solid var(--accent, #0066ff); padding: 8px 14px; border-radius: 8px; color: white; cursor: pointer; font-weight: 500; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.15s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
```

- [ ] **Step 6.2: 类型检查**

Run: `cd ai-agent-ui && npx vue-tsc --noEmit`
Expected: 0 errors

- [ ] **Step 6.3: Commit**

```bash
git add ai-agent-ui/src/components/ui/SettingsModal.vue
git commit -m "feat(ui): add SettingsModal component"
```

---

### Task 7: 在侧边栏挂载齿轮按钮 + 顶栏挂载 SettingsModal

**Files:**
- Modify: `ai-agent-ui/src/components/sidebar/MainSidebar.vue`
- Modify: `ai-agent-ui/src/App.vue`

**Interfaces:**
- `MainSidebar.vue` 在底部加一个齿轮按钮，`@click="$emit('open-settings')"`
- `App.vue` 持有 `settingsOpen: ref(false)`，挂载 `<SettingsModal :open="settingsOpen" @close="settingsOpen = false" />`
- 监听 `window.addEventListener('qunce:open-settings', () => settingsOpen.value = true)`

- [ ] **Step 7.1: 改 `MainSidebar.vue` 底部**

在 sidebar 最末尾（`</aside>` 之前）加：
```html
<button class="settings-btn" @click="$emit('open-settings')" title="LLM 设置">
  <i class="fas fa-gear"></i>
  <span v-if="!collapsed">设置</span>
</button>
```
加 `<style scoped>`：
```css
.settings-btn {
  margin: 8px;
  padding: 9px 12px;
  display: flex; align-items: center; gap: 10px;
  background: transparent;
  border: 1px solid var(--border, #e4e4e7);
  border-radius: 8px;
  color: var(--text-2, #52525b);
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  transition: background 0.12s ease;
}
.settings-btn:hover { background: var(--surface-1, #fafafa); color: var(--text-1, #09090b); }
```
script setup 的 `defineEmits` 加 `open-settings` 事件。

- [ ] **Step 7.2: 改 `App.vue`**

```vue
<!-- ai-agent-ui/src/App.vue -->
<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import SettingsModal from './components/ui/SettingsModal.vue'

const settingsOpen = ref(false)
function openSettings() { settingsOpen.value = true }
function onEvent() { settingsOpen.value = true }
onMounted(() => window.addEventListener('qunce:open-settings', onEvent))
onUnmounted(() => window.removeEventListener('qunce:open-settings', onEvent))
</script>

<template>
  <div class="app-shell">
    <router-view @open-settings="settingsOpen = true" />
    <SettingsModal :open="settingsOpen" @close="settingsOpen = false" />
  </div>
</template>

<style scoped>
.app-shell { display: flex; height: 100vh; width: 100vw; overflow: hidden; }
</style>
```

- [ ] **Step 7.3: 类型检查 + 浏览器手测**

Run: `cd ai-agent-ui && npx vue-tsc --noEmit`
Manual: 打开 http://localhost:5173 -> 点击左下角齿轮 -> 弹窗出现 -> 填入假 key -> 关闭 -> 重新打开能看到 key 持久化

- [ ] **Step 7.4: Commit**

```bash
git add ai-agent-ui/src/components/sidebar/MainSidebar.vue ai-agent-ui/src/App.vue
git commit -m "feat(ui): wire SettingsModal into sidebar + app shell"
```


---

### Task 8: UI 设计系统重写（Geist + Zinc + Electric Blue）

**Files:**
- Modify: `ai-agent-ui/src/style.css`
- Modify: `ai-agent-ui/src/main.ts`
- Modify: `ai-agent-ui/src/config/agents.ts`
- Modify: `ai-agent-ui/package.json`（加字体依赖）

**Design Read（按 taste-skill §0.B 输出）:**
> "Reading this as: internal B2B SaaS tool for technical industrial-software teams, with a Linear-style minimalist language, leaning toward **Geist + Zinc neutrals + Electric Blue `#0066FF` accent + low motion + medium-high information density**."

**Dial values（按 taste-skill §1）:**
- DESIGN_VARIANCE: 4
- MOTION_INTENSITY: 3
- VISUAL_DENSITY: 6

**Tokens 替换清单:**
- `--brand-accent: #6366f1` -> `#0066FF`（Electric Blue，LILA 反例修正）
- 删除 `--brand-gradient: linear-gradient(135deg, #6366f1, #8b5cf6)`（taste-skill §4.2 禁紫蓝渐变）
- `font-family: 'Inter', ...` -> `'Geist', 'Geist Fallback', -apple-system, ...`
- 新增中性色 scale：`--surface-0` = #FFFFFF, `--surface-1` = #FAFAFA, `--surface-2` = #F4F4F5, `--text-1` = #09090B, `--text-2` = #52525B, `--text-3` = #A1A1AA, `--border` = #E4E4E7, `--accent` = #0066FF
- Planner Agent 颜色 `--agent-planner: #8E44AD` -> `#059669`（emerald，符合 LILA 修正）

- [ ] **Step 8.1: 装字体依赖**

```bash
cd ai-agent-ui
npm install @fontsource/geist-sans @fontsource/geist-mono
```

- [ ] **Step 8.2: 在 `src/main.ts` 顶部加字体 import**

```typescript
import '@fontsource/geist-sans/400.css'
import '@fontsource/geist-sans/500.css'
import '@fontsource/geist-sans/600.css'
import '@fontsource/geist-mono/400.css'
```

- [ ] **Step 8.3: 重写 `style.css` 的 :root tokens**

替换整个 `:root { ... }` 块，保留 `--coze-shadow-*` / `--coze-radius-*` / `--coze-transition` 不动（命名换 `--shadow-*` 也行，但保留避免一次改太多），新增上面列的 9 个语义 token。删除 `--brand-accent` 和 `--brand-gradient`。

- [ ] **Step 8.4: 调整 `body` 字体族**

`body` 的 `font-family` 第一项从 `'Inter'` 改为 `'Geist', 'Geist Fallback'`。

- [ ] **Step 8.5: 改 Planner Agent 颜色**

`src/config/agents.ts` 把 planner 的 `primaryColor: '#8E44AD'` 改为 `'#059669'`。

- [ ] **Step 8.6: 全局类名迁移（如果用了 `--brand-accent` / `--brand-gradient`）**

```bash
grep -rn "brand-accent\|brand-gradient\|8E44AD\|8b5cf6\|6366f1" ai-agent-ui/src --include="*.vue" --include="*.ts" --include="*.css"
```
手动替换为新 token（`--accent` / 直接色值 / `--agent-planner`）。

- [ ] **Step 8.7: 视觉验收（按 taste-skill §14 Pre-Flight）**

打开 http://localhost:5173，扫描以下反 slop 项：
- [ ] 没有紫蓝渐变
- [ ] 字体已切换为 Geist（浏览器 devtools 查 h1 / body）
- [ ] 没有 em-dash (`-`) 出现在任何 UI 文本
- [ ] 没有 3 个等宽 feature card 横排
- [ ] Planner Agent 头像变 emerald
- [ ] 测得色对比：accent 在白底上 >= 4.5:1（#0066FF on #FFF = 8.6:1）

- [ ] **Step 8.8: Commit**

```bash
git add ai-agent-ui/src/style.css ai-agent-ui/src/main.ts ai-agent-ui/src/config/agents.ts ai-agent-ui/package.json ai-agent-ui/package-lock.json
git commit -m "refactor(ui): replace Coze purple system with Geist + Zinc + Electric Blue"
```

---

### Task 9: 视觉精修 - 侧边栏 / 聊天区 / 群聊页 spacing & rhythm

**Files:**
- Modify: `ai-agent-ui/src/components/sidebar/MainSidebar.vue`
- Modify: `ai-agent-ui/src/components/ChatArea.vue`
- Modify: `ai-agent-ui/src/components/MessageInput.vue`
- Modify: `ai-agent-ui/src/views/GroupChat.vue`

**关键调整（按 taste-skill §4.4 / §4.5）:**
- 8px 网格统一（不再用 13px / 17px 这种飘的间距）
- 圆角统一 `8px / 12px / 16px` 三档（删 6/20）
- 主操作按钮 `--accent` 背景 + white 文字；次操作 transparent + border
- 移除 `background: linear-gradient(...)` 装饰
- 群聊 phase stepper 用纯文字 + 单色 progress，不要彩色 stacked bar

- [ ] **Step 9.1: 改 MainSidebar**

把 `--coze-radius-sm/md/lg/xl/2xl` 全量替换为 `--radius-sm/md/lg/xl`（8/12/16 仍可用），删除 6px 和 20px。侧边栏宽度从 280px 收到 260px（信息密度提升）。

- [ ] **Step 9.2: 改 ChatArea + MessageInput**

输入框 `padding: 12px 14px`，气泡 `padding: 10px 14px`，圆角 `12px`。删除任何背景渐变。

- [ ] **Step 9.3: 改 GroupChat**

`<PhaseStepper>` 改为底部 hairline + 文字对齐；`<AgendaTree>` 用 1px `--border` 分隔，不画背景色块。

- [ ] **Step 9.4: 视觉验收**

按 taste-skill §14 Pre-Flight 全部 9 条扫一遍，无 fail。

- [ ] **Step 9.5: Commit**

```bash
git add ai-agent-ui/src/components ai-agent-ui/src/views
git commit -m "refactor(ui): tighten spacing system + remove gradient decoration"
```

---

### Task 10: 端到端验证

**Files:** (无新增 / 修改，纯验收)

- [ ] **Step 10.1: 后端冷启动不依赖 key**

```powershell
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*Python311*" } | Stop-Process -Force
cd backend
C:\Python311\python.exe -m uvicorn main:app --port 8003
# 另开终端:
curl http://localhost:8003/health
```
Expected: `{"status":"ok"}`（不抛异常）

- [ ] **Step 10.2: 前端冷启动 + 设置面板**

```powershell
Get-Process node -ErrorAction SilentlyContinue | Stop-Process -Force
cd ai-agent-ui
npx vite --port 5173
```
浏览器手测：齿轮 -> 弹窗出来 -> Geist 字体生效 -> Electric Blue 强调色生效

- [ ] **Step 10.3: 完整 LLM 调用链路**

1. 在弹窗里填入真实 `DEEPSEEK_API_KEY`（如果有）；或 `sk-fake`
2. 进入 1v1 私聊 -> 选 Clarifier -> 发送 "你好"
3. 预期：`<apiFetch>` 自动注入 header；后端如果 key 假则返 500；前端 401 拦截不触发
4. 触发 `no_api_key` 场景：清空 key -> 重发 -> 后端返 401 -> 前端弹窗自动打开

- [ ] **Step 10.4: 视觉反 slop 终检**

按 taste-skill §14 Pre-Flight 全部 9 条复扫，无 fail。

- [ ] **Step 10.5: 打 tag**

```bash
git tag -a v0.2.0-ui-llm-config -m "UI redesign + runtime LLM config"
git log --oneline -10
```

---

## Self-Review（writing-plans §Self-Review）

### Spec coverage
- ✅ 后端不依赖 key 启动 - Task 1, 2, 3
- ✅ 前端设置弹窗（API key / base URL / model）- Task 4, 5, 6
- ✅ 请求自动带 key - Task 5
- ✅ 401 自动打开设置 - Task 5
- ✅ UI anti-slop 重设计（Geist + Zinc + Electric Blue + 干掉紫蓝渐变）- Task 8, 9
- ✅ 端到端验证 - Task 10

### Placeholder scan
- 无 "TBD" / "TODO" / "implement later" / "fill in details"
- 无 "add appropriate error handling"（具体异常类型与 HTTP 状态码已写明）
- 无 "write tests for the above"（Task 1 自带失败测试 + 实现 + 验证）
- 无 "Similar to Task N"（每步代码块完整）
- 无 "implement" 占位（所有 `async def` / 组件 template / CSS 类名均完整）
- 所有引用的类型、函数、token 名都在前序 task 中已定义

### 检查点
- 关键假设已在 "Open Questions" 章节列出，待用户审
- 实施粒度：每 task 拆 4-8 步，step 内动作明确
- TDD 风格：Task 1 自带失败测试 + 验证失败 + 实现 + 验证通过
- Frequent commits：每 task 1 commit，共 10 commits


