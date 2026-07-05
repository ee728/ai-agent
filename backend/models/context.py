"""上下文管理 Pydantic 模型"""
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from enum import Enum


class AgentRole(str, Enum):
    CLARIFIER = "clarifier"
    DECOMPOSER = "decomposer"
    REVIEWER = "reviewer"
    PLANNER = "planner"


class ConclusionCategory(str, Enum):
    FUNCTIONAL = "functional"
    TECHNICAL = "technical"
    QUALITY = "quality"
    PLANNING = "planning"


class Conclusion(BaseModel):
    id: str
    content: str
    source_agent: AgentRole
    source_mode: Literal["one-on-one", "group", "human"]
    confirmed_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    category: ConclusionCategory = ConclusionCategory.FUNCTIONAL
    immutable: bool = False


class RoundSummary(BaseModel):
    round_number: int
    speaker_agent: AgentRole
    confirmed_conclusions: list[str] = []      # Conclusion IDs
    pending_topics: list[str] = []
    agent_knowledge_summary: str = ""
    raw_token_count: int = 0
    distilled_token_count: int = 0


class Correction(BaseModel):
    id: str
    target_conclusion_id: Optional[str] = None
    target_round_number: Optional[int] = None
    content: str
    scope: Literal["specific", "broad"] = "specific"
    applied_at: Optional[str] = None


class ProjectContext(BaseModel):
    project_id: str
    name: str
    domain: str = ""
    original_requirement: str
    public_conclusions: list[Conclusion] = []
    round_summaries: list[RoundSummary] = []
    corrections: list[Correction] = []
    project_memory: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class DiscussionState(BaseModel):
    """群聊讨论的运行时状态"""
    discussion_round: int = 0
    current_speaker: Optional[AgentRole] = None
    speaker_queue: list[AgentRole] = []
    is_complete: bool = False
    complete_reason: str = ""
    loop_count: int = 0         # 循环次数（最多 MAX_DISCUSSION_LOOPS）
    total_tokens: int = 0
    last_planner_summary: str = ""
    pending_issues: list[str] = []  # Planner 认为尚未解决的问题
