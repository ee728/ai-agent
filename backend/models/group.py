"""群聊相关 Pydantic 模型"""
from pydantic import BaseModel
from typing import Optional
from .context import Correction


class GroupChatRequest(BaseModel):
    project_id: str
    requirement: Optional[str] = None  # 可选，如果项目已创建则可省略


class GroupCorrectRequest(BaseModel):
    project_id: str
    corrections: list[Correction]
