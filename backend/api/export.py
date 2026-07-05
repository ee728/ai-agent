"""导出API"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response, FileResponse
from pathlib import Path

from context.manager import ContextManager
from export_engine.html_report import HTMLReportGenerator
from export_engine.excel_exporter import ExcelExporter
from export_engine.markdown_exporter import MarkdownExporter

router = APIRouter(prefix="/api/v1/export", tags=["export"])

_context_manager: ContextManager | None = None


def init_export_api(ctx_mgr: ContextManager):
    global _context_manager
    _context_manager = ctx_mgr


@router.get("/{project_id}/html")
async def export_html(project_id: str):
    """导出交互HTML报告"""
    ctx = _context_manager.get_project(project_id)
    if not ctx:
        raise HTTPException(404, f"项目 {project_id} 不存在")

    generator = HTMLReportGenerator()
    html = generator.generate(
        project_name=ctx.name,
        original_requirement=ctx.original_requirement,
        conclusions=ctx.public_conclusions,
        final_delivery=ctx.project_memory or "",
        domain=ctx.domain,
    )
    return Response(content=html, media_type="text/html; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename=report_{project_id}.html"})


@router.get("/{project_id}/xlsx")
async def export_xlsx(project_id: str):
    """导出Excel任务清单"""
    ctx = _context_manager.get_project(project_id)
    if not ctx:
        raise HTTPException(404, f"项目 {project_id} 不存在")

    exporter = ExcelExporter()
    output = exporter.export(
        project_name=ctx.name,
        conclusions=ctx.public_conclusions,
    )
    return Response(content=output.getvalue(),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment; filename=tasks_{project_id}.xlsx"})


@router.get("/{project_id}/md")
async def export_markdown(project_id: str):
    """导出Markdown技术文档"""
    ctx = _context_manager.get_project(project_id)
    if not ctx:
        raise HTTPException(404, f"项目 {project_id} 不存在")

    exporter = MarkdownExporter()
    md = exporter.export(
        project_name=ctx.name,
        original_requirement=ctx.original_requirement,
        conclusions=ctx.public_conclusions,
        final_delivery=ctx.project_memory or "",
        domain=ctx.domain,
    )
    return Response(content=md, media_type="text/markdown; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename=design_{project_id}.md"})
