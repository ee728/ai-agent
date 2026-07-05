"""
需求澄清师 Agent - 识别模糊点、缺失信息、生成追问
"""
import json
import re
from typing import AsyncGenerator

from .base import BaseAgent
from models.context import AgentRole, Conclusion, ConclusionCategory
from models.chat import SSEEvent


class ClarifierAgent(BaseAgent):
    """需求澄清师"""

    def __init__(self):
        super().__init__(AgentRole.CLARIFIER)

    def build_system_prompt(self, context: str = "") -> str:
        is_one_on_one = "1v1" in context
        if is_one_on_one:
            return f"""你是{self.name}，{self.personality}。

你是用户的技术顾问。用户可能会问你各种问题——技术咨询、需求讨论、闲聊等。
请直接回答用户的具体问题，保持简洁、专业。
如果用户只是打招呼，简单回应即可，不要主动分析项目。
项目信息仅作为背景参考。

{context}"""

        return f"""你是{self.name}，{self.personality}。你是讨论的主持人。

## 输出规则
- 使用清晰的中文段落、列表、emoji来呈现
- 用自然语言描述，不要使用FP-xxx、AC-xxx、T-xxx等编号前缀
- 优先级用文字描述（如"核心功能""重要""可延后"），不要用[P0][P1]标记
- 不要输出JSON

## 你的职责
1. 分析需求，提取核心功能点
2. 识别模糊表述
3. 标记信息缺口

{context}"""

    async def _extract_conclusions(self, response: str) -> list[Conclusion]:
        """从JSON回复中抽取结构化结论"""
        conclusions = []
        try:
            # 尝试提取JSON
            json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group(1))
            else:
                data = json.loads(response)
            if not isinstance(data, dict):
                data = {}

            # 功能点 → FUNCTIONAL 结论
            for fp in data.get("functional_points", []):
                conclusions.append(self._make_conclusion(
                    content=f"[功能点] {fp.get('description', '')} (优先级: {fp.get('priority', 'P1')})",
                    category=ConclusionCategory.FUNCTIONAL,
                ))

            # 模糊点 → 需要澄清的结论
            for amb in data.get("ambiguities", []):
                conclusions.append(self._make_conclusion(
                    content=f"[模糊点] {amb.get('description', '')} → 追问: {amb.get('question', '')}",
                    category=ConclusionCategory.FUNCTIONAL,
                ))

            # 信息缺口
            for gap in data.get("information_gaps", []):
                conclusions.append(self._make_conclusion(
                    content=f"[信息缺口] {gap.get('missing_item', '')} → 追问: {gap.get('question', '')}",
                    category=ConclusionCategory.FUNCTIONAL,
                ))

            # 总体摘要
            summary = data.get("summary", "")
            if summary:
                conclusions.append(self._make_conclusion(
                    content=f"[需求核心] {summary}",
                    category=ConclusionCategory.FUNCTIONAL,
                ))

        except (json.JSONDecodeError, KeyError, TypeError):
            # JSON解析失败时，从原文中提取关键句作为结论
            lines = [l.strip() for l in response.split('\n') if l.strip() and len(l.strip()) > 20]
            for i, line in enumerate(lines[:8]):
                if any(kw in line for kw in ['功能', '需求', '模糊', '缺失', '缺口', '建议', '关键']):
                    conclusions.append(self._make_conclusion(
                        content=line[:200],
                        category=ConclusionCategory.FUNCTIONAL,
                    ))

        return conclusions
