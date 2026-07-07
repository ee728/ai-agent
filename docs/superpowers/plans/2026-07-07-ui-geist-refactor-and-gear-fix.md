# UI 全站 Geist 化 + 设置按钮修复 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把"群策"全站从 Coze 紫蓝 AI-slop 风格统一为 Geist + Zinc + Electric Blue 的 calm B2B 工作台视觉，修齿轮按钮 bug，并确保所有页面（OneOnOneChat / GroupChat / ResultPreview）+ 9 个组件视觉一致。

**Architecture:**
- **Token 系统重写**：`style.css` 删 Coze M3 (`--md-sys-color-*`)，新建 Geist 语义系统 (`--surface-*`, `--text-*`, `--border`, `--accent`, `--radius-*`, `--shadow-*`)
- **逐组件重写**：12 个 .vue 文件按 token 替换 + 删 LILA 残留 + 删装饰 + 改 CTA 颜色
- **Gear 按钮 bug 修**：定义 `openSettingsPanel()` 函数替代 inline `window.dispatchEvent`
- **Gear 按钮视觉统一**：用新 Geist tokens，hover + focus 态跟 Agent 列表项一致

**Tech Stack:**
- Vue 3 + TypeScript + Pinia + Vite（不变）
- @fontsource/geist-sans + geist-mono（已装）
- Playwright（已装）做视觉回归验证

**Reference Spec:** `docs/superpowers/specs/2026-07-07-ui-geist-refactor-design.md`

## Global Constraints

- **严禁保留 Coze M3 紫蓝 token**（`#6750A4` / `#EADDFF` / `#625B71`）
- **严禁紫蓝渐变**（taste-skill §4.2 LILA rule）
- **严禁 em-dash 在 UI 文本**（taste-skill §9.G）
- **严禁 3-column equal feature cards**（taste-skill §9.C）— 4 个 Agent 卡需用不规则布局（hero 1 大 + 3 小，或 2+2 不对称）
- **严禁装饰渐变球**（taste-skill §9.F）— 全部删
- **严禁装饰 emoji 字符串 strip**（`BRAND. MOTION. SPATIAL.` 之类）
- **严禁 Inter 字体**（taste-skill §4.1）— 用 Geist
- **保持后端兼容**：不改 API、不改路由
- **保持项目结构**：不引入新依赖

---

## File Structure

### 修改
- `ai-agent-ui/src/style.css` — 重写 :root tokens
- `ai-agent-ui/src/App.vue` — 可能微调（如果需要）
- `ai-agent-ui/src/components/sidebar/MainSidebar.vue` — gear bug 修 + 视觉统一
- `ai-agent-ui/src/components/ui/EmptyStateGuide.vue` — 主页空状态 Geist 化
- `ai-agent-ui/src/components/ui/ProjectCreateModal.vue` — 视觉 token 化
- `ai-agent-ui/src/components/ui/DecisionGate.vue` — 视觉 token 化
- `ai-agent-ui/src/components/ChatArea.vue` — 视觉 token 化
- `ai-agent-ui/src/components/MessageInput.vue` — 视觉 token 化
- `ai-agent-ui/src/components/chat/MessageRenderer.vue` — 视觉 token 化
- `ai-agent-ui/src/components/chat/ThinkBlock.vue` — 视觉 token 化
- `ai-agent-ui/src/components/chat/TimelineBar.vue` — 视觉 token 化
- `ai-agent-ui/src/components/group/AgendaTree.vue` — 视觉 token 化
- `ai-agent-ui/src/components/group/PhaseStepper.vue` — 视觉 token 化
- `ai-agent-ui/src/views/OneOnOneChat.vue` — 空状态引用 EmptyStateGuide
- `ai-agent-ui/src/views/GroupChat.vue` — 顶栏 + 左侧 Geist 化
- `ai-agent-ui/src/views/ResultPreview.vue` — hero 改浅色 + 按钮改 Electric Blue + 删装饰
- `ai-agent-ui/src/components/ui/SettingsModal.vue` — 确认 token 一致性

### 新增
- `ai-agent-ui/scripts/visual-audit.py`（可选）— Playwright 截图对比脚本

---

## Task 1: 修齿轮按钮 bug（已修，commit 验证）

**Files:** `ai-agent-ui/src/components/sidebar/MainSidebar.vue`

- [x] **Step 1.1: 定义 `openSettingsPanel()` 函数**

在 `<script setup>` 顶部加：
```ts
function openSettingsPanel() {
  window.dispatchEvent(new CustomEvent('qunce:open-settings'))
}
```

- [x] **Step 1.2: 改 @click handler**

```vue
<button class="settings-btn" @click="openSettingsPanel" title="LLM 设置">
```

- [x] **Step 1.3: 验证**

Playwright 模拟点击 → modal 出现（已 commit `0d34ac0` 之后修复）

---

## Task 2: 重写 style.css Token 系统

**Files:** `ai-agent-ui/src/style.css`

**Interfaces:** 替换整个 :root token 块 + 删 Coze 紫蓝 + 删装饰渐变 + body 字体保留 Geist

- [ ] **Step 2.1: 清 Vite 缓存**（防 HMR 怪状态）

Run: `Remove-Item ai-agent-ui/node_modules/.vite -Recurse -Force`

- [ ] **Step 2.2: 重写 :root**

完整替换 `:root { ... }` 块为新 Geist 语义系统（参考 design doc 的 token 列表）。

- [ ] **Step 2.3: 删 Coze 装饰渐变球 CSS**

grep `conic-gradient|radial-gradient|linear-gradient.*135deg.*6366f1`，替换/删除。

- [ ] **Step 2.4: body 字体保留 Geist**

`body { font-family: 'Geist', ... }`（已改，确认）

- [ ] **Step 2.5: 重启 Vite + Playwright 截图回归**

跑 `npx vite build` + 截图主页对比（应只剩白底，无紫蓝）

- [ ] **Step 2.6: Commit**

`git commit -m "refactor(ui): replace Coze M3 tokens with Geist semantic system"`

---

## Task 3: 侧边栏视觉统一

**Files:** `ai-agent-ui/src/components/sidebar/MainSidebar.vue`

**Interfaces:**
- "1v1 私聊"高亮改 `var(--accent-soft)` 背景 + `var(--accent)` 文字
- brand "群策" 改中性色
- gear 按钮用新 Geist tokens

- [ ] **Step 3.1: 找 Coze 引用并替换**

```bash
grep -n "md-sys-color-primary\|md-sys-color-primary-container\|#6750A4\|#EADDFF" ai-agent-ui/src/components/sidebar/MainSidebar.vue
```

- [ ] **Step 3.2: 替换 mode-tab active 状态**

`.mode-tab.active { background: var(--accent-soft); color: var(--accent); }`（替代 Coze primary-container）

- [ ] **Step 3.3: 替换 brand 区颜色**

`.brand { color: var(--text-1); }`（不再用 primary purple）

- [ ] **Step 3.4: settings-btn 视觉统一**

```css
.settings-btn {
  margin: 8px;
  padding: 9px 12px;
  display: flex; align-items: center; gap: 10px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm, 8px);
  color: var(--text-2);
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
}
.settings-btn:hover {
  background: var(--surface-2);
  color: var(--text-1);
  border-color: var(--border-strong);
}
.settings-btn:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
```

- [ ] **Step 3.5: 截图验证** + commit

---

## Task 4: 主页空状态 Geist 化

**Files:** `ai-agent-ui/src/components/ui/EmptyStateGuide.vue`, `ai-agent-ui/src/views/OneOnOneChat.vue`

**Interfaces:**
- 4 Agent 卡 → 不规则布局（hero 1 大 + 3 小 或 2x2 错位）
- CTA 改 Electric Blue + 圆角 12px + 加 font-weight: 500
- 删装饰渐变球
- 段落 max-width: 65ch

- [ ] **Step 4.1: 删装饰球**

```html
<!-- 删 -->
<div class="bg-orb bg-orb-1"></div>
<div class="bg-orb bg-orb-2"></div>
```

- [ ] **Step 4.2: 改 CTA 按钮**

```html
<button class="cta-primary">开始分析</button>
```
```css
.cta-primary {
  background: var(--accent);
  color: var(--accent-on);
  padding: 10px 20px;
  border-radius: var(--radius-md, 12px);
  font-weight: 500;
  border: 1px solid var(--accent);
  cursor: pointer;
  transition: background 0.12s ease;
}
.cta-primary:hover { background: var(--accent-hover); }
```

- [ ] **Step 4.3: 改 4 卡布局 → 不规则**

将 4 个等宽卡改为：第一个占满宽度（hero），其余 3 个并排。CSS Grid: `grid-template-columns: 1fr 1fr 1fr; grid-template-rows: auto auto;` 第一项 `grid-column: 1 / -1;`

- [ ] **Step 4.4: 段落 max-width 65ch**

`.subtitle { max-width: 65ch; margin: 0 auto; }`

- [ ] **Step 4.5: 截图验证 + commit**

---

## Task 5: 群聊页 Geist 化

**Files:** `ai-agent-ui/src/views/GroupChat.vue`

**Interfaces:**
- 顶部 4 圆头像 → 不规则（3+1 或 hero+3）
- 左侧 2x2 统计 → 紧凑列表或 Geist 化网格
- 4 工作阶段 → 紧凑列表（不用 4 个独立卡）
- 删装饰渐变球
- 段 "开始工作" 按钮保留 Electric Blue

- [ ] **Step 5.1: 找装饰球 + Coze token 引用**

```bash
grep -n "orb\|conic-gradient\|#6750A4\|#EADDFF\|#6366f1" ai-agent-ui/src/views/GroupChat.vue
```

- [ ] **Step 5.2: 删装饰球 + Coze 紫蓝**

- [ ] **Step 5.3: 改顶部 4 Agent 头像布局**

不规则：`grid-template-columns: repeat(4, 1fr);` + 第 1 个 `grid-column: 1 / 3;` 占双宽

- [ ] **Step 5.4: 改左侧 4 工作阶段 → 紧凑列表**

`.phase-item { display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-bottom: 1px solid var(--border); }`

- [ ] **Step 5.5: 改 2x2 统计网格 → Geist 化**

`.stat-card { background: var(--surface-1); border: 1px solid var(--border); border-radius: var(--radius-sm, 8px); padding: 12px; }`

- [ ] **Step 5.6: 截图验证 + commit**

---

## Task 6: 结果页 Geist 化（最深改动）

**Files:** `ai-agent-ui/src/views/ResultPreview.vue`

**Interfaces:**
- **顶部深色 hero 改浅色**（`--surface-0` + `--text-1`）
- **HTML 报告按钮改 Electric Blue**（替代红色）
- 4 分类卡 → 不规则布局
- 删粉绿渐变装饰球
- 删 footer 时间戳
- "开始群聊讨论"按钮也改 Electric Blue

- [ ] **Step 6.1: 删装饰球 + 改 hero 背景**

```css
.rp-hero {
  background: var(--surface-0);
  color: var(--text-1);
  border-bottom: 1px solid var(--border);
  padding: 32px 24px;
}
/* 删 .orb-1, .orb-2, .orb-3 */
```

- [ ] **Step 6.2: 改 HTML 报告按钮**

`.btn-html-report { background: var(--accent); color: var(--accent-on); }`（不再用 red）

- [ ] **Step 6.3: 改 4 分类卡布局**

不规则：第一项 grid-column: 1 / 3; 其余 1fr

- [ ] **Step 6.4: 删 footer 时间戳**

- [ ] **Step 6.5: 改"开始群聊讨论"按钮**

`.btn-start { background: var(--accent); ... }`（不是 red）

- [ ] **Step 6.6: 截图验证 + commit**

---

## Task 7: 其它组件 token 化（批量）

**Files:** 9 个 .vue 组件

**Interfaces:** 删 `var(--md-sys-color-*)` 引用 + Inter 硬编码 → 用 Geist tokens

- [ ] **Step 7.1: 找所有 Coze token 引用**

```bash
grep -rn "var(--md-sys-color-\|font-family:.*Inter" ai-agent-ui/src
```

- [ ] **Step 7.2: 批量替换（每文件 1 commit 太碎，合并 1 commit）**

`md-sys-color-primary` → `accent`
`md-sys-color-on-primary` → `accent-on`
`md-sys-color-primary-container` → `accent-soft`
`md-sys-color-secondary` → `text-2`
`md-sys-color-surface` → `surface-0`
`md-sys-color-surface-container` → `surface-1`
`md-sys-color-surface-container-high` → `surface-2`
`md-sys-color-on-surface` → `text-1`
`md-sys-color-on-surface-variant` → `text-2`
`md-sys-color-outline` → `border-strong`
`md-sys-color-outline-variant` → `border`
`font-family: 'Inter'` → `font-family: 'Geist'`

- [ ] **Step 7.3: Playwright 5 页截图 + 视觉对比**

确认：
- 主页：白底 + Geist 字体 + Electric Blue CTA + 不规则 4 卡
- 群聊：白底 + 紧凑列表 + 浅色统计
- 结果：浅色 hero + Electric Blue 按钮 + 删装饰球
- 设置 modal：仍然 Geist 风格
- 侧边栏：1v1 高亮 Electric Blue 浅 + brand 中性

- [ ] **Step 7.4: Commit**

`git commit -m "refactor(ui): batch replace Coze M3 tokens with Geist semantic system across 9 components"`

---

## Task 8: 端到端验证

**Files:** (无新增 / 修改，纯验收)

- [ ] **Step 8.1: 后端 + 前端服务都在跑**

- [ ] **Step 8.2: Playwright 5 页面截图回归**

确认 5 个页面（chat/1on1/group/results/settings modal）都符合 Geist 系统

- [ ] **Step 8.3: 齿轮按钮点击 → modal 出现**

- [ ] **Step 8.4: 后端 15 tests 仍 pass**

`cd backend && C:\Python311\python.exe -m pytest tests/`

- [ ] **Step 8.5: vite build 通过**

`cd ai-agent-ui && npx vite build`

- [ ] **Step 8.6: taste-skill §14 Pre-Flight 9 条全部扫一遍**

无 fail

- [ ] **Step 8.7: Commit + tag**

`git tag -a v0.3.0-geist-refactor -m "Full-site Geist refactor + gear button bug fix"`

---

## Self-Review（writing-plans §Self-Review）

### Spec coverage
- ✅ 修齿轮按钮 bug — Task 1
- ✅ Token 系统重写 — Task 2
- ✅ 侧边栏视觉统一 — Task 3
- ✅ 主页空状态 — Task 4
- ✅ 群聊页 — Task 5
- ✅ 结果页 — Task 6
- ✅ 其它 9 组件 token 化 — Task 7
- ✅ 端到端验证 — Task 8

### Placeholder scan
- 无 "TBD" / "TODO"
- 无 "add appropriate error handling"
- 无 "write tests for the above"
- 无 "Similar to Task N" 简略引用
- 无 "implement" 占位

### 检查点
- 8 tasks 拆 5-7 步
- 每步动作明确（grep / sed / Playwright 截图 / commit）
- TDD 风格：每 task 1 commit，共 8 commits
- 风险 mitigation 已写明（Vite 缓存清、Playwright 截图对比）