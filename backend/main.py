"""
群策 - FastAPI 入口
"""
import sys
from pathlib import Path

# 确保 backend 目录在 Python path 中
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import API_HOST, API_PORT, CORS_ORIGINS
from context.manager import ContextManager
from knowledge.store import get_knowledge_store
from knowledge.retriever import get_retriever

# 初始化全局服务
context_manager = ContextManager()
knowledge_store = get_knowledge_store()
retriever = get_retriever()

# 初始化API路由
from api.chat import router as chat_router, init_chat_api
from api.group import router as group_router, init_group_api
from api.context import router as context_router, init_context_api
from api.project import router as project_router, init_project_api
from api.export import router as export_router, init_export_api
from api.llm_settings import router as llm_settings_router
from llm.settings import load_settings_from_disk

init_chat_api(context_manager)
init_group_api(context_manager)
init_context_api(context_manager)
init_project_api(context_manager)
init_export_api(context_manager)

# 启动前预加载 LLM settings
_initial = load_settings_from_disk()
print('[启动] LLM settings:', _initial.to_dict())

# 创建 FastAPI 应用
app = FastAPI(
    title="群策 API",
    description="AI多智能体协同研发平台 - 将模糊需求熔炼为可执行任务包",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(chat_router)
app.include_router(group_router)
app.include_router(context_router)
app.include_router(project_router)
app.include_router(export_router)
app.include_router(llm_settings_router)


@app.get("/")
async def root():
    return {
        "name": "群策 API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.on_event("startup")
async def startup():
    """启动时加载知识库数据"""
    from pathlib import Path
    data_dir = Path(__file__).parent / "knowledge" / "data"
    files = {
        "business_domain": data_dir / "business_cards.json",
        "tech_components": data_dir / "tech_components.json",
        "ac_templates": data_dir / "ac_templates.json",
        "risk_checklist": data_dir / "risk_checklist.json",
    }
    for collection, filepath in files.items():
        if filepath.exists():
            try:
                count = knowledge_store.load_from_json(collection, str(filepath))
                print(f"[知识库] {collection}: 加载 {count} 条记录")
            except Exception as e:
                print(f"[知识库] {collection}: 加载失败 - {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=API_HOST, port=API_PORT, reload=True)
