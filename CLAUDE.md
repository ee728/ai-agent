# 群策 — AI 多智能体协同分析平台

基于多 Agent 协同的工业软件需求分析平台。四个 AI Agent（需求澄清师、技术拆解师、质量审查师、交付规划师）按议题制流程，逐条讨论、对抗审查，将模糊需求转化为可执行开发任务包。

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue 3 + TypeScript + Vite + Pinia + Vue Router |
| 后端 | Python FastAPI + SSE 流式 |
| LLM | DeepSeek API（OpenAI 兼容协议） |
| 知识库 | ChromaDB（向量存储） |

## 目录结构

```
ai-agent-master/
├── ai-agent-ui/                  # 前端 Vue 3 项目
│   ├── src/
│   │   ├── main.ts               # 入口（Pinia + Router）
│   │   ├── App.vue               # 根组件（router-view）
│   │   ├── style.css             # 全局样式 + Coze 设计令牌
│   │   ├── types/index.ts        # TypeScript 类型定义
│   │   ├── config/agents.ts      # 4 Agent 配置
│   │   ├── router/index.ts       # /chat, /group, /results
│   │   ├── api/client.ts         # SSE 流式 API 客户端
│   │   ├── stores/               # Pinia 状态管理
│   │   │   ├── projectStore.ts   # 多项目管理 + localStorage 持久化
│   │   │   ├── groupStore.ts     # 群聊状态
│   │   │   ├── agentStore.ts     # Agent 信息
│   │   │   └── chatStore.ts      # 1v1 聊天状态
│   │   ├── views/                # 页面视图
│   │   │   ├── OneOnOneChat.vue  # 1v1 私聊页
│   │   │   ├── GroupChat.vue     # 群聊讨论页
│   │   │   └── ResultPreview.vue # 结果交付页
│   │   └── components/
│   │       ├── sidebar/MainSidebar.vue  # 三模式侧边栏
│   │       ├── ChatArea.vue             # 1v1 聊天区
│   │       ├── MessageInput.vue         # 消息输入框
│   │       ├── chat/
│   │       │   ├── ThinkBlock.vue       # 思考块折叠
│   │       │   ├── TimelineBar.vue      # Agent 时间线
│   │       │   └── MessageRenderer.vue  # 消息美化渲染
│   │       ├── group/
│   │       │   ├── PhaseStepper.vue     # 阶段指示器
│   │       │   └── AgendaTree.vue       # 议题跟踪树
│   │       └── ui/
│   │           ├── EmptyStateGuide.vue  # 主页引导
│   │           ├── DecisionGate.vue     # 结论确认弹窗
│   │           └── ProjectCreateModal.vue # 项目创建
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
├── backend/                       # Python FastAPI 后端
│   ├── main.py                    # FastAPI 入口
│   ├── config.py                  # 配置（API keys、Agent 定义）
│   ├── requirements.txt           # Python 依赖
│   ├── api/                       # REST API 路由
│   │   ├── chat.py                # 1v1 聊天 SSE 流式
│   │   ├── group.py               # 群聊 SSE 流式
│   │   ├── project.py             # 项目管理
│   │   ├── context.py             # 上下文查询
│   │   └── export.py              # 导出接口
│   ├── agents/                    # 4 个 Agent 实现
│   │   ├── base.py                # Agent 基类
│   │   ├── clarifier.py           # 需求澄清师
│   │   ├── decomposer.py          # 技术拆解师
│   │   ├── reviewer.py            # 质量审查师
│   │   └── planner.py             # 交付规划师
│   ├── orchestration/
│   │   └── engine.py              # 议题制编排引擎
│   ├── context/
│   │   ├── manager.py             # 上下文管理器
│   │   └── distillation.py        # 上下文蒸馏
│   ├── knowledge/
│   │   ├── store.py               # ChromaDB 存储
│   │   └── retriever.py           # 知识检索
│   ├── llm/
│   │   └── client.py              # DeepSeek LLM 客户端
│   ├── models/                    # Pydantic 数据模型
│   │   ├── chat.py
│   │   ├── context.py
│   │   └── group.py
│   └── export_engine/             # 报告导出
│       ├── html_report.py
│       ├── markdown_exporter.py
│       └── excel_exporter.py
└── CLAUDE.md
```

## 运行方式

### 环境要求

- **Node.js**: v22+（`C:\Users\Admin\AppData\Local\nodejs\node-v22.11.0-win-x64\node.exe`）
- **Python**: 3.10+
- **包管理器**: npm（前端）、pip（后端）

### 前端

```bash
cd ai-agent-ui
npm install
npx vite --port 5173
```

### 后端

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8003 --reload
```

### 开发代理

Vite 配置代理 `/api` → `http://localhost:8003`

## 核心架构

### 4 个 Agent

| Agent | 角色 | 色彩 | 职责 |
|-------|------|------|------|
| 需求澄清师 | 资深 BA | 蓝 `#4A90D9` | 分析需求、提出议题 |
| 技术拆解师 | 全栈架构师 | 绿 `#27AE60` | 技术方案、任务拆解 |
| 质量审查师 | QA 专家 | 橙 `#E67E22` | 对抗审查、挑刺 |
| 交付规划师 | 技术 PM | 紫 `#8E44AD` | 汇总整合、交付包 |

### 议题制讨论流程

```
Phase 0: 议程生成
  Clarifier 分析需求 → 生成结构化议程 JSON

Phase 1: 逐议题对抗讨论
  对每个议题:
    Clarifier 提出 → Decomposer 拆解 → Reviewer 审查
    → (如发现问题) Decomposer 回应 → Reviewer 再审查
    → 直到 Reviewer 无异议 → Planner 一句话总结
  每个类别完成后: Planner 汇总

Phase 2: Planner 最终交付
  综合所有类别 → 流式输出完整交付包
```

### 交互模式

- **1v1 私聊**: 选择单个 Agent 对话，项目信息作为背景
- **群聊**: 全自动议题制讨论，Agent 点名发言 + 对抗审查
- **结果**: 查看交付包、导出 HTML/Excel/Markdown
