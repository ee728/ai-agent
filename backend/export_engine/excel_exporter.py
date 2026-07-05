"""Excel导出器 - 生成多Sheet任务清单"""
from io import BytesIO
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side


class ExcelExporter:
    """Excel导出"""

    def export(self, project_name: str, conclusions: list,
               final_delivery: str = "") -> BytesIO:
        wb = openpyxl.Workbook()

        # 颜色定义
        header_fill = PatternFill(start_color="1a2235", end_color="1a2235", fill_type="solid")
        header_font = Font(color="e2e8f0", bold=True, size=11)
        p0_fill = PatternFill(start_color="fef2f2", end_color="fef2f2", fill_type="solid")
        p1_fill = PatternFill(start_color="fffbeb", end_color="fffbeb", fill_type="solid")
        thin_border = Border(
            left=Side(style='thin', color='e5e7eb'),
            right=Side(style='thin', color='e5e7eb'),
            top=Side(style='thin', color='e5e7eb'),
            bottom=Side(style='thin', color='e5e7eb'),
        )

        # ===== Sheet 1: 任务清单 =====
        ws1 = wb.active
        ws1.title = "任务清单"
        ws1.append(["任务ID", "标题", "类型", "优先级", "估时(人天)", "依赖", "状态"])
        for cell in ws1[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')
            cell.border = thin_border

        # 从结论中提取任务
        task_conclusions = [c for c in conclusions
                           if 'T-' in (c.content if hasattr(c, 'content') else str(c))]
        for i, c in enumerate(task_conclusions[:50]):
            content = c.content if hasattr(c, 'content') else str(c.get('content', str(c)))
            priority = 'P0' if 'P0' in content else 'P1' if 'P1' in content else 'P2'
            row = [f"T-{i+1:03d}", content[:100], "开发", priority, "?", "", "待开始"]
            ws1.append(row)
            for cell in ws1[ws1.max_row]:
                cell.border = thin_border
                if priority == 'P0':
                    cell.fill = p0_fill

        _auto_width(ws1)

        # ===== Sheet 2: 验收标准 =====
        ws2 = wb.create_sheet("验收标准")
        ws2.append(["编号", "验收标准描述", "关联功能", "验证方式", "状态"])
        for cell in ws2[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.border = thin_border

        quality_items = [c for c in conclusions
                        if _get_safe_category(c) in ('quality',)]
        for i, c in enumerate(quality_items[:30]):
            content = c.content if hasattr(c, 'content') else str(c.get('content', str(c)))
            ws2.append([f"AC-{i+1:03d}", content[:200], "-", "人工验证", "待验证"])
            for cell in ws2[ws2.max_row]:
                cell.border = thin_border
        _auto_width(ws2)

        # ===== Sheet 3: 风险矩阵 =====
        ws3 = wb.create_sheet("风险矩阵")
        ws3.append(["编号", "风险描述", "严重程度", "缓解措施", "状态"])
        for cell in ws3[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.border = thin_border

        risk_fill = PatternFill(start_color="fef2f2", end_color="fef2f2", fill_type="solid")
        risks = [c for c in conclusions
                if any(kw in (c.content if hasattr(c, 'content') else str(c))
                       for kw in ['风险', 'critical', '🔴', '严重'])]
        for i, c in enumerate(risks[:15]):
            content = c.content if hasattr(c, 'content') else str(c.get('content', str(c)))
            ws3.append([f"RSK-{i+1:03d}", content[:200], "高", "待制定", "开放"])
            for cell in ws3[ws3.max_row]:
                cell.border = thin_border
                cell.fill = risk_fill
        _auto_width(ws3)

        output = BytesIO()
        wb.save(output)
        output.seek(0)
        return output


def _get_safe_category(conclusion) -> str:
    if hasattr(conclusion, 'category'):
        return conclusion.category.value if hasattr(conclusion.category, 'value') else str(conclusion.category)
    if isinstance(conclusion, dict):
        return conclusion.get('category', 'functional')
    return 'functional'


def _auto_width(ws):
    for col in ws.columns:
        max_len = 0
        for cell in col:
            try:
                max_len = max(max_len, len(str(cell.value or '')))
            except Exception:
                pass
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 60)
