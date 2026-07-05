# 宝信奶龙 — 环境配置与运行指南

## 一、环境要求总览

| 依赖 | 版本 | 用途 |
|------|------|------|
| **Node.js** | v22.11.0（推荐 18+） | 前端构建与开发服务 |
| **Python** | 3.10+ | 后端 API 与 Agent 引擎 |
| **npm** | 随 Node.js 自带 | 前端包管理 |
| **pip** | 随 Python 自带 | 后端包管理 |
| **Git** | 任意版本 | 代码版本管理（可选） |
| **DeepSeek API Key** | — | LLM 调用 |

---

## 二、第一步：安装 Node.js

### 2.1 下载安装

官网下载 v22.x LTS：https://nodejs.org/

安装时勾选「Add to PATH」。

### 2.2 验证

```bash
node --version   # 应输出 v22.x.x
npm --version    # 应输出 10.x.x
```

---

## 三、第二步：安装 Python

### 3.1 下载安装

官网下载 3.10+：https://www.python.org/downloads/

安装时勾选「Add Python to PATH」。

### 3.2 验证

```bash
python --version   # 应输出 Python 3.10+
pip --version      # 应输出 22.x+
```

---

## 四、第三步：配置 DeepSeek API Key

### 4.1 获取 Key

前往 https://platform.deepseek.com/ 注册并获取 API Key。

### 4.2 写入配置文件

编辑 `backend/.env`：

```env
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
```

> 如果 `.env` 文件不存在，在 `backend/` 目录下手动创建。

---

## 五、第四步：安装项目依赖

### 5.1 前端依赖

```bash
cd ai-agent/ai-agent-ui
npm install
```

**前端包列表（package.json）：**

| 包 | 版本 | 用途 |
|----|------|------|
| vue | ^3.4.21 | 前端框架 |
| vue-router | ^4.3.0 | 路由 |
| pinia | ^2.1.7 | 状态管理 |
| marked | ^12.0.0 | Markdown 渲染 |
| vite | ^4.5.3 | 构建工具（dev） |
| typescript | ^5.0.2 | 类型检查（dev） |
| @vitejs/plugin-vue | ^4.6.2 | Vite Vue 插件（dev） |
| vue-tsc | ^1.8.27 | Vue TS 检查（dev） |

### 5.2 后端依赖

```bash
cd backend
pip install -r requirements.txt
```

**后端包列表（requirements.txt）：**

| 包 | 版本 | 用途 |
|----|------|------|
| fastapi | >=0.104.0 | Web 框架 |
| uvicorn | >=0.24.0 | ASGI 服务器 |
| openai | >=1.6.0 | DeepSeek API 客户端（OpenAI 兼容协议） |
| chromadb | >=0.4.18 | 向量数据库（知识库 RAG） |
| pydantic | >=2.5.0 | 数据模型校验 |
| python-docx | >=1.0.0 | Word 文档导出 |
| openpyxl | >=3.1.0 | Excel 导出 |
| jinja2 | >=3.1.0 | HTML 模板引擎 |
| sse-starlette | >=1.6.0 | SSE 流式响应 |

> 首次运行 ChromaDB 会自动下载 ONNX embedding 模型（约 80MB），请保持网络畅通。

---

## 六、第五步：启动项目

### 6.1 启动后端

```bash
cd backend
uvicorn main:app --reload --port 8000
```

验证：浏览器打开 http://localhost:8000/health → 返回 `{"status":"ok"}`

API 文档：http://localhost:8000/docs

### 6.2 启动前端

```bash
cd ai-agent/ai-agent-ui
npx vite --port 5173
```

验证：浏览器打开 http://localhost:5173

### 6.3 一键启动脚本（Windows）

在项目根目录创建 `start.bat`：

```batch
@echo off
echo Starting backend...
start "Backend" cmd /c "cd /d %~dp0backend && python -m uvicorn main:app --port 8000"
echo Starting frontend...
start "Frontend" cmd /c "cd /d %~dp0ai-agent\ai-agent-ui && npx vite --port 5173"
echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:5173
```

> Vite 已配置代理：前端 `/api/*` 请求自动转发到 `http://localhost:8000`，无需手动处理跨域。

---

## 七、项目目录结构

```
st_ai/
├── CLAUDE.md                     # 项目说明
├── SETUP.md                      # 本文件（环境配置指南）
├── DESIGN_PROPOSAL.md            # 方案设计书
├── restart.bat                   # 重启脚本
│
├── ai-agent/                     # 前端
│   └── ai-agent-ui/
│       ├── package.json          # 前端依赖
│       ├── vite.config.ts        # Vite 配置（含 API 代理）
│       ├── tsconfig.json         # TypeScript 配置
│       ├── index.html            # 入口 HTML
│       └── src/
│           ├── main.ts           # 入口（Router + Pinia）
│           ├── App.vue           # 根组件（多模式外壳）
│           ├── types.ts          # TypeScript 类型定义
│           ├── style.css         # 全局样式 + Agent 颜色变量
│           ├── views/            # 三个页面视图
│           │   ├── OneOnOneChat.vue    # 1对1 私聊
│           │   ├── GroupChat.vue       # 群聊讨论（主页面）
│           │   └── ResultPreview.vue   # 讨论结果
│           ├── components/       # 可复用组件
│           │   ├── chat/         # 聊天组件
│           │   └── ...
│           ├── stores/           # Pinia 状态管理
│           │   ├── agentStore.ts
│           │   ├── chatStore.ts
│           │   ├── projectStore.ts
│           │   └── groupStore.ts
│           ├── api/              # HTTP + SSE 客户端
│           │   └── client.ts
│           └── router/           # Vue Router 配置
│               └── index.ts
│
└── backend/                      # 后端
    ├── main.py                   # FastAPI 入口
    ├── config.py                 # 全局配置
    ├── requirements.txt          # Python 依赖
    ├── .env                      # API Key（需手动创建）
    ├── api/                      # REST API 路由
    │   ├── chat.py               # 1对1 聊天
    │   ├── group.py              # 群聊讨论
    │   ├── context.py            # 上下文管理
    │   ├── project.py            # 项目管理
    │   └── export.py             # 报告导出
    ├── agents/                   # 4 个 Agent 实现
    │   ├── base.py               # 基类
    │   ├── clarifier.py          # 需求澄清师
    │   ├── decomposer.py         # 技术拆解师
    │   ├── reviewer.py           # 质量审查师（对抗角色）
    │   └── planner.py            # 交付规划师
    ├── orchestration/            # 编排引擎
    │   └── engine.py             # 多阶段辩论流水线
    ├── context/                  # 三层上下文管理
    │   ├── manager.py            # 上下文管理器
    │   └── distillation.py       # 蒸馏引擎
    ├── knowledge/                # 知识库（RAG）
    │   ├── store.py              # ChromaDB 封装
    │   ├── retriever.py          # 检索器
    │   └── data/                 # 知识 JSON 数据
    │       ├── business_cards.json
    │       ├── tech_components.json
    │       ├── ac_templates.json
    │       └── risk_checklist.json
    ├── export_engine/            # 报告导出
    │   ├── html_report.py        # 交互式 HTML
    │   ├── excel_exporter.py     # Excel
    │   └── markdown_exporter.py  # Markdown
    ├── llm/                      # LLM 客户端
    │   └── client.py             # DeepSeek API
    └── models/                   # Pydantic 模型
        ├── chat.py
        ├── context.py
        └── group.py
```

---

## 八、常见问题

### Q: ChromaDB 首次启动卡住

首次运行时 ChromaDB 会下载 ONNX embedding 模型（`all-MiniLM-L6-v2`，约 80MB）。等待下载完成即可。如果下载失败，手动删除 `~/.cache/chroma/` 目录后重试。

### Q: 端口被占用

```bash
# Windows 查看端口占用
netstat -ano | findstr :8000
netstat -ano | findstr :5173

# 杀死占用进程
taskkill /F /PID <进程号>
```

### Q: DeepSeek API 调用失败

1. 检查 `backend/.env` 中的 API Key 是否正确
2. 检查网络是否能访问 `https://api.deepseek.com`
3. 检查 API 账户余额是否充足

### Q: 前端编译报错

```bash
cd ai-agent/ai-agent-ui
rm -rf node_modules
npm install
npx vite build
```

### Q: Python 导入报错

确保在 `backend/` 目录下运行，Python 会自动将该目录加入搜索路径。

---

## 九、开发端口一览

| 服务 | 端口 | 说明 |
|------|------|------|
| 前端开发服务器 | 5173 | Vite HMR 热更新 |
| 后端 API 服务器 | 8000 | FastAPI + Swagger 文档 |
| Vite 代理 | 5173 → 8000 | `/api/*` 自动转发 |
