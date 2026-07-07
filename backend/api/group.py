"""群聊API - 多Agent自动化讨论"""
import json
import uuid
from fastapi import APIRouter, HTTPException, Depends
from sse_starlette.sse import EventSourceResponse

from models.group import GroupChatRequest, GroupCorrectRequest
from models.context import Correction
from context.manager import ContextManager
from orchestration.engine import OrchestrationEngine
from llm.client import LLMClient
from api.llm_settings import get_current_llm

router = APIRouter(prefix="/api/v1/group", tags=["group"])

_context_manager: ContextManager | None = None
_engine: OrchestrationEngine | None = None


def init_group_api(ctx_mgr: ContextManager):
    global _context_manager, _engine
    _context_manager = ctx_mgr
    _engine = OrchestrationEngine(ctx_mgr)


@router.post("/start")
async def start_group_chat(req: GroupChatRequest, llm: LLMClient = Depends(get_current_llm)):
    """启动群聊讨论"""
    ctx = _context_manager.get_project(req.project_id)
    if not ctx:
        raise HTTPException(404, f"项目 {req.project_id} 不存在")

    session_id = str(uuid.uuid4())

    async def event_generator():
        async for event in _engine.run_pipeline(req.project_id, session_id, llm=llm):
            event_data = event.model_dump(exclude_none=True)
            yield {"event": event.type, "data": json.dumps(event_data, ensure_ascii=False)}

    return EventSourceResponse(event_generator())


@router.post("/correct")
async def correct_and_restart(req: GroupCorrectRequest, llm: LLMClient = Depends(get_current_llm)):
    """注入人工修正并重新讨论"""
    ctx = _context_manager.get_project(req.project_id)
    if not ctx:
        raise HTTPException(404, f"项目 {req.project_id} 不存在")

    session_id = str(uuid.uuid4())

    async def event_generator():
        async for event in _engine.run_pipeline(
            req.project_id, session_id,
            llm=llm,
            corrections=req.corrections,
        ):
            event_data = event.model_dump(exclude_none=True)
            yield {"event": event.type, "data": json.dumps(event_data, ensure_ascii=False)}

    return EventSourceResponse(event_generator())