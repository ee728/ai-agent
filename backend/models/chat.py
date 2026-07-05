"""聊天相关 Pydantic 模型"""
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime


class ChatRequest(BaseModel):
    project_id: str
    agent_role: Literal["clarifier", "decomposer", "reviewer", "planner"]
    message: str
    mode: Literal["one-on-one", "group"] = "one-on-one"


class ChatResponse(BaseModel):
    session_id: str
    stream_url: str


class MessageOut(BaseModel):
    role: Literal["user", "bot", "system"]
    content: str
    time: str
    agent_role: Optional[str] = None
    message_type: Literal["chat", "conclusion", "correction", "system"] = "chat"
    conclusion_id: Optional[str] = None
    round_number: Optional[int] = None


class SSEEvent(BaseModel):
    type: Literal[
        "token", "conclusion", "round_end", "discussion_complete",
        "agent_start", "agent_end", "adversarial_finding", "error",
        "system", "refined_content",
        # 议题制新增
        "agenda_created", "category_start", "topic_start",
        "topic_resolved", "category_complete",
    ]
    agent_role: Optional[str] = None
    content: Optional[str] = None
    conclusion: Optional[dict] = None
    adversarial_finding: Optional[dict] = None
    round_number: Optional[int] = None
    discussion_complete: Optional[bool] = None
    final_summary: Optional[str] = None
    error: Optional[str] = None
    # 议题制新增字段
    agenda: Optional[dict] = None
    category_index: Optional[int] = None
    category_name: Optional[str] = None
    topic_count: Optional[int] = None
    topic_id: Optional[str] = None
    topic_name: Optional[str] = None
    topic_index: Optional[int] = None
    summary: Optional[str] = None
