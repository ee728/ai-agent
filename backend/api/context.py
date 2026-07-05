"""上下文管理API"""
from fastapi import APIRouter, HTTPException

from models.context import Conclusion
from context.manager import ContextManager

router = APIRouter(prefix="/api/v1/context", tags=["context"])

_context_manager: ContextManager | None = None


def init_context_api(ctx_mgr: ContextManager):
    global _context_manager
    _context_manager = ctx_mgr


@router.get("/{project_id}")
async def get_context(project_id: str):
    """获取项目上下文"""
    ctx = _context_manager.get_project(project_id)
    if not ctx:
        raise HTTPException(404, f"项目 {project_id} 不存在")
    return ctx.model_dump()


@router.post("/{project_id}/conclusion/confirm")
async def confirm_conclusion(project_id: str, conclusion_id: str):
    """确认一条结论（标记为公开+不可变）"""
    result = _context_manager.confirm_conclusion(project_id, conclusion_id)
    if not result:
        raise HTTPException(404, f"结论 {conclusion_id} 不存在")
    return {"success": True, "conclusion": result.model_dump()}
