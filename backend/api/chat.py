"""聊天API - 1对1对话（SSE流式）"""
import json, uuid, asyncio
from fastapi import APIRouter, HTTPException, Request, Depends
from sse_starlette.sse import EventSourceResponse

from models.chat import ChatRequest, SSEEvent
from models.context import AgentRole, Conclusion
from context.manager import ContextManager
from agents import ClarifierAgent, DecomposerAgent, ReviewerAgent, PlannerAgent
from llm.client import LLMClient
from api.llm_settings import get_current_llm

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])

_context_manager: ContextManager | None = None
_agents: dict = {}
_pending_messages: dict[str, dict] = {}  # session_id -> {message, project_id, agent_role, mode}


def init_chat_api(ctx_mgr: ContextManager):
    global _context_manager, _agents
    _context_manager = ctx_mgr
    _agents = {
        AgentRole.CLARIFIER: ClarifierAgent(),
        AgentRole.DECOMPOSER: DecomposerAgent(),
        AgentRole.REVIEWER: ReviewerAgent(),
        AgentRole.PLANNER: PlannerAgent(),
    }


@router.post("/send")
async def send_message(req: ChatRequest):
    """发送消息，返回SSE流URL"""
    if req.agent_role not in [r.value for r in AgentRole]:
        raise HTTPException(400, f"Invalid agent role: {req.agent_role}")

    session_id = str(uuid.uuid4())
    _pending_messages[session_id] = {
        "message": req.message,
        "project_id": req.project_id,
        "agent_role": req.agent_role,
        "mode": req.mode,
    }
    return {
        "session_id": session_id,
        "stream_url": f"/api/v1/chat/stream/{session_id}",
    }


@router.get("/stream/{session_id}")
async def stream_chat(session_id: str, request: Request, llm: LLMClient = Depends(get_current_llm)):
    """SSE流式聊天 - 使用存储的消息"""
    pending = _pending_messages.pop(session_id, None)
    if not pending:
        raise HTTPException(404, "Session not found or expired")

    agent_role_str = pending["agent_role"]
    project_id = pending["project_id"]
    user_message = pending["message"]
    mode = pending["mode"]

    try:
        role = AgentRole(agent_role_str)
    except ValueError:
        raise HTTPException(400, f"Invalid agent role: {agent_role_str}")

    agent = _agents.get(role)
    if not agent:
        raise HTTPException(500, "Agent not initialized")

    agent.bind_llm(llm)  # 注入当前请求的 LLMClient（来自 settings）

    async def event_generator():
        # 组装上下文
        context = ""
        history = []
        if _context_manager:
            if mode == "one-on-one":
                history = _context_manager.get_agent_private_history(project_id, agent_role_str)
                base_ctx = _context_manager.assemble_group_context(project_id, role, 1)
                context = "【1v1对话模式】以下项目信息仅作为背景参考。请直接回答用户的问题，不要进行全量需求分析。\n\n" + base_ctx
            else:
                context = _context_manager.assemble_group_context(project_id, role, 1)

        # Agent 流式生成
        full_response = ""
        try:
            async for sse_event in agent.generate_stream(
                user_message=user_message,
                context=context,
                conversation_history=history if history else None,
            ):
                event_data = sse_event.model_dump(exclude_none=True)
                yield {"event": sse_event.type, "data": json.dumps(event_data, ensure_ascii=False)}
                if sse_event.type == "token":
                    full_response += (sse_event.content or "")
                elif sse_event.type == "conclusion" and sse_event.conclusion:
                    conclusion = Conclusion(**sse_event.conclusion)
                    if mode == "one-on-one":
                        conclusion.source_mode = "one-on-one"
                    if _context_manager:
                        _context_manager.add_public_conclusion(project_id, conclusion)
        except Exception as e:
            yield {"event": "error", "data": json.dumps({"error": str(e)})}

        if _context_manager and mode == "one-on-one" and full_response:
            from datetime import datetime
            _context_manager.append_to_agent_history(project_id, agent_role_str, {
                "role": "user", "content": user_message,
                "time": datetime.now().isoformat(), "agent_role": agent_role_str,
            })
            _context_manager.append_to_agent_history(project_id, agent_role_str, {
                "role": "assistant", "content": full_response,
                "time": datetime.now().isoformat(), "agent_role": agent_role_str,
            })

    return EventSourceResponse(event_generator())