"""项目管理API"""
from fastapi import APIRouter
from pydantic import BaseModel

from context.manager import ContextManager

router = APIRouter(prefix="/api/v1/project", tags=["project"])

_context_manager: ContextManager | None = None


def init_project_api(ctx_mgr: ContextManager):
    global _context_manager
    _context_manager = ctx_mgr


class CreateProjectRequest(BaseModel):
    name: str
    requirement: str
    domain: str = "ethercat"


@router.post("/create")
async def create_project(req: CreateProjectRequest):
    """创建新项目"""
    pid = _context_manager.create_project(
        name=req.name,
        requirement=req.requirement,
        domain=req.domain,
    )
    return {"project_id": pid, "name": req.name}


@router.get("/list")
async def list_projects():
    """列出所有项目"""
    projects = []
    for pid, ctx in _context_manager._projects.items():
        projects.append({
            "project_id": pid,
            "name": ctx.name,
            "domain": ctx.domain,
            "created_at": ctx.created_at,
        })
    return {"projects": projects}


@router.get("/{project_id}")
async def get_project(project_id: str):
    """获取项目详情"""
    ctx = _context_manager.get_project(project_id)
    if not ctx:
        from fastapi import HTTPException
        raise HTTPException(404, f"项目 {project_id} 不存在")
    return ctx.model_dump()
