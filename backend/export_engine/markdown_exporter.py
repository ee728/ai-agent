"""Markdown导出器 - 生成可提交Git的技术文档"""
from datetime import datetime


class MarkdownExporter:
    """Markdown导出"""

    def export(self, project_name: str, original_requirement: str,
               conclusions: list, final_delivery: str = "",
               domain: str = "ethercat") -> str:
        """生成Markdown文档"""
        lines = [
            f"# ⚡ 群策 · 技术设计文档",
            f"",
            f"> 项目: **{project_name}** | 领域: {domain}",
            f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"> 由 AI多智能体协同平台 自动生成",
            f"",
            f"---",
            f"",
            f"## 一、原始需求",
            f"",
            f"```",
            f"{original_requirement}",
            f"```",
            f"",
            f"## 二、需求分析结论",
            f"",
        ]

        # 按类别分组
        for cat, title in [("functional", "### 2.1 功能点分析"),
                           ("technical", "### 2.2 技术任务拆解"),
                           ("quality", "### 2.3 质量审查与验收"),
                           ("planning", "### 2.4 交付规划")]:
            items = [c for c in conclusions if _get_safe_category(c) == cat]
            if items:
                lines.append(title)
                lines.append("")
                for c in items:
                    content = c.content if hasattr(c, 'content') else str(c.get('content', str(c)))
                    lines.append(f"- {content[:300]}")
                lines.append("")

        if final_delivery:
            lines.extend([
                f"## 三、最终交付方案",
                f"",
                final_delivery,
                f"",
            ])

        lines.extend([
            f"---",
            f"",
            f"*本文档由「群策」AI多智能体协同平台自动生成*",
        ])

        return "\n".join(lines)

    def save(self, project_name: str, original_requirement: str,
             conclusions: list, final_delivery: str = "",
             output_path: str = "", domain: str = "ethercat") -> str:
        """保存为.md文件"""
        md = self.export(project_name, original_requirement,
                         conclusions, final_delivery, domain)
        if not output_path:
            from config import DATA_DIR
            from pathlib import Path
            output_path = str(DATA_DIR / "exports" / f"design_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_text(md, encoding="utf-8")
        return output_path


def _get_safe_category(conclusion) -> str:
    if hasattr(conclusion, 'category'):
        return conclusion.category.value if hasattr(conclusion.category, 'value') else str(conclusion.category)
    if isinstance(conclusion, dict):
        return conclusion.get('category', 'functional')
    return 'functional'
