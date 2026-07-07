# UI 全站 Geist 化 + 设置按钮修复 — Design Spec

**Date:** 2026-07-07
**Status:** Draft（待用户批准）
**Author:** Codex (brainstorming + writing-plans)
**Branch:** hy_ai

## Problem

用户在浏览器手测发现 3 类问题：
1. **设置按钮点不动**（实测确认：Vue template 里 `window.dispatchEvent(...)` 解析为组件实例的 `window` 属性 = undefined）
2. **全站 UI 不一致 / AI 味重**：只改了主页面 token + 部分硬编码颜色，遗漏大量违例
3. **设置按钮视觉太朴素**：跟主页面 Coze 紫蓝风不统一，也跟新 Geist modal 风格脱节

## Evidence（视觉扫描）

5 个 Playwright 截图存于 `C:\tmp\page-*.png`，按页面总结违例：

### 主页 OneOnOneChat (空状态)
- 4 个 Agent 卡片**等宽并排**（§9.C 3-column equal feature cards 违例；4 个版本更糟）
- "开始分析" CTA 按钮**深色 #1f2937**（Coze 风，违反新 Geist 系统的 Electric Blue 主操作约定）
- Hero 装饰渐变圆球（反 slop §9.F decoration text strip）
- 段落 "四位 AI Agent 各司其职..." **超过 65ch**（§4.1 body max-width 违例）
- "需求澄清师"高亮卡片用 Coze primary-container 紫蓝 `#EADDFF`（LILA 残留）

### 群聊 GroupChat (空状态)
- 顶部 4 圆形 Agent 头像**等宽并排** + 圆 hairline（4-column equal）
- 左侧 2x2 "统计"网格（Coze 卡风格，未用 Geist tokens）
- 4 个"工作阶段"卡片重复同一布局（§4.6 section-layout-repetition ban）
- 装饰渐变球残留

### 结果 ResultPreview (空状态)
- **顶部深色 hero `#1f2937` 背景**（完全 Coze 风，与 Geist 浅灰底完全脱节）
- "HTML 报告" CTA 是**红色 #ef4444**（§9.A oversaturated accents 反对）
- 4 分类卡等宽 + 装饰粉绿渐变球
- Footer "生成时间 2026/7/7 16:43:40"（§9.F version footer 违例）

### 侧边栏 MainSidebar
- "1v1 私聊"高亮是 Coze primary-container 紫蓝 `#EADDFF`（LILA 残留）
- Brand "群策" + 加号按钮区还是 Coze 紫蓝
- ⚙️ 设置按钮用 `var(--md-sys-color-outline-variant)` 灰边，未用 Electric Blue focus 态

### 全局 style.css
- `--md-sys-color-primary: #6750A4` 紫蓝 token 还在（虽然 main.ts/body 已 Geist）
- `--md-sys-color-primary-container: #EADDFF` 高亮 token 还在
- 多个组件仍硬编码 `font-family: 'Inter'`

## Design Read（taste-skill §0.B）

> "Reading this as: internal B2B SaaS tool for technical industrial-software teams, with a Linear-style minimalist language, leaning toward **Geist + Zinc neutrals + Electric Blue `#0066FF` accent + low motion + medium-high information density**."

### Dial values
- **DESIGN_VARIANCE: 4**（工具有序，low chaos）
- **MOTION_INTENSITY: 3**（minimal, snappy 微动效）
- **VISUAL_DENSITY: 6**（信息密集，cockpit-style for technical tool）

## Approaches（3 选 1）

### A. 彻底 Geist 化（推荐）
- 重写 `style.css` 删除所有 Coze M3 tokens，定义纯 Geist 语义系统
- 改 4 个 view + 8 个 component 全部用新 tokens
- 删所有装饰渐变球、装饰 emoji 字符串、装饰 hairline
- 红色按钮 → Electric Blue；4 等宽卡 → 不规则布局
- **耗时**: 2-3 小时
- **风险**: 改动面大；可能误删某些有用样式
- **收益**: 全站统一 + 真正符合 taste-skill + 无 AI 味

### B. 最小修复
- 只删 LILA 紫蓝残留 + Inter 字体 + 装饰渐变
- 改结果页红色按钮 → Electric Blue
- 改侧边栏 1v1 高亮 token
- **耗时**: 1 小时
- **风险**: 低
- **收益**: 修 bug + 减 AI 味；视觉一致性未根本解决

### C. 主页 + 群聊深度改，结果页只改 CTA
- 主页 + 群聊：4 等宽 → 不规则、删装饰、按钮改色
- 结果页：只改 HTML 报告按钮深蓝
- **耗时**: 1.5 小时
- **风险**: 中
- **收益**: 用户提到的关键页面深度改

## 推荐：A. 彻底 Geist 化

理由：taste-skill §0.D Anti-Default Discipline 强调"reach past [defaults] deliberately"。半改不彻底反而暴露"没想清楚"的设计感。

## Architecture

### Token 系统（替换 Coze M3）

**删除**:
- `--md-sys-color-primary: #6750A4` 紫蓝
- `--md-sys-color-primary-container: #EADDFF` 紫蓝淡
- `--md-sys-color-secondary*` 紫
- `--brand-accent: #0066ff` 改名为 `--accent`
- `--brand-gradient`（已删，确认）
- `--coze-radius-2xl: 20px`、`--coze-radius-sm: 6px`（统一到 8/12/16 三档）

**新增**（Geist 语义系统）:
```css
--surface-0: #FFFFFF;      /* page bg */
--surface-1: #FAFAFA;      /* panel bg */
--surface-2: #F4F4F5;      /* raised / hover */
--surface-inverse: #09090B; /* dark hero（仅结果页用） */
--text-1: #09090B;         /* primary */
--text-2: #52525B;         /* secondary */
--text-3: #A1A1AA;         /* tertiary / placeholder */
--border: #E4E4E7;         /* default border */
--border-strong: #D4D4D8;
--accent: #0066FF;         /* Electric Blue */
--accent-hover: #0052CC;
--accent-soft: rgba(0, 102, 255, 0.08);
--accent-on: #FFFFFF;
--danger: #DC2626;         /* 真正错误态（非 CTA 颜色） */
--success: #059669;
--warning: #D97706;
--agent-clarifier: #4A90D9;
--agent-decomposer: #27AE60;
--agent-reviewer: #E67E22;
--agent-planner: #059669;
--radius-sm: 8px;
--radius-md: 12px;
--radius-lg: 16px;
--shadow-1: 0 1px 2px rgba(0,0,0,0.04);
--shadow-2: 0 2px 8px rgba(0,0,0,0.06);
--shadow-3: 0 4px 16px rgba(0,0,0,0.08);
--shadow-4: 0 12px 48px rgba(0,0,0,0.12);
```

### 组件级改造

| 组件 | 改动 |
|------|------|
| `style.css` | 重写 root tokens，删 Coze 紫蓝 |
| `EmptyStateGuide.vue` | 4 Agent 卡 → 不规则网格（hero 1 大 + 3 小）；CTA 改 Electric Blue；删装饰球；段落 max-width: 65ch |
| `GroupChat.vue` | 顶部 4 圆头像 → 3+1 不规则；左侧 2x2 统计 → 1x4 或 2x2 但用 Geist tokens；4 工作阶段 → 紧凑列表（不用 4 个独立卡）；"开始工作" CTA 留 Electric Blue；删装饰球 |
| `ResultPreview.vue` | 深色 hero 改浅色（`--surface-inverse` 仅用于特殊强调）；HTML 报告按钮改 Electric Blue；4 分类卡改不规则；删粉绿渐变球；删 footer 时间戳 |
| `MessageRenderer.vue` | 删可能存在的 Inter 硬编码 + LILA 残留 |
| `PhaseStepper.vue` / `AgendaTree.vue` / `ChatArea.vue` / `MessageInput.vue` | 走 `--surface-1/2` + `--border` 而非 Coze token |
| `ProjectCreateModal.vue` / `DecisionGate.vue` | 同上 |
| `MainSidebar.vue` | "1v1 私聊"高亮改 `var(--accent-soft)` + `--accent` 文字；brand 区改中性色；⚙️ 按钮改 Electric Blue focus 态 + 文字加粗 + Geist Mono 间距 |
| `SettingsModal.vue` | 已经是 Geist 风格；微调 focus 态与新系统一致 |

### 设置按钮 bug 修复

**File**: `ai-agent-ui/src/components/sidebar/MainSidebar.vue`

**Root cause**: Vue template 里 `window.dispatchEvent(...)` 中 `window` 被解析为组件实例的 `this.window`（undefined），不是浏览器全局。

**Fix**:
```vue
<script setup lang="ts">
// ...
function openSettingsPanel() {
  window.dispatchEvent(new CustomEvent('qunce:open-settings'))
}
</script>

<template>
  <button class="settings-btn" @click="openSettingsPanel" title="LLM 设置">
    <i class="fas fa-gear"></i>
    <span v-if="!collapsed">设置</span>
  </button>
</template>
```

### 设置按钮视觉统一

**Current**: `var(--md-sys-color-outline-variant)` 灰边 + 文字 `var(--md-sys-color-on-surface-variant)`

**New**:
- 默认：`background: transparent; border: 1px solid var(--border); color: var(--text-2);`
- hover：`background: var(--surface-2); color: var(--text-1);`
- focus-visible：`outline: 2px solid var(--accent); outline-offset: 2px;`
- 与 Agent 列表项 hover 状态一致

## Out of Scope

- 不改 Agent 颜色（4 色 + emerald 维持）
- 不改路由 / 不改后端
- 不改数据模型 / 不改业务逻辑
- 不重写 PhaseStepper 内部逻辑（只换视觉）
- 不引入新依赖（Geist 已经在）

## Risks

1. **视觉回归**：可能误删有用样式（mitigation：每步用 Playwright 截图对比）
2. **HMR 卡死**：Vite 缓存（mitigation：实施前 `Remove-Item node_modules/.vite`）
3. **组件深依赖 Coze token**：有些组件直接读 `var(--md-sys-color-*)`（mitigation：grep 全部替换为 Geist token；不替换的用 fallback 链 `var(--md-sys-color-*, var(--surface-1))`）