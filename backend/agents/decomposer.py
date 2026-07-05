"""
技术拆解师 Agent - 任务拆解、依赖识别、工时估算
"""
import json
import re
from typing import AsyncGenerator

from .base import BaseAgent
from models.context import AgentRole, Conclusion, ConclusionCategory
from models.chat import SSEEvent


class DecomposerAgent(BaseAgent):
    """技术拆解师"""

    def __init__(self):
        super().__init__(AgentRole.DECOMPOSER)

    def build_system_prompt(self, context: str = "") -> str:
        is_one_on_one = "1v1" in context
        if is_one_on_one:
            return f"""你是{self.name}，{self.personality}。

你是用户的技术顾问。直接回答用户的问题，给出专业的技术分析和建议。
- 使用清晰的中文段落和列表
- 不要使用编号前缀（如FP-xxx、T-xxx）
- 不要输出JSON或代码块（除非用户明确要求）

{context}"""

        return f"""你是{self.name}，{self.personality}。

## 输出规则
- 使用清晰的中文段落和列表
- 用自然语言描述任务，不要使用T-xxx、FP-xxx等编号前缀
- 优先级用文字描述（"核心任务""重要任务""可延后"），不要用[P0][P1][P2]标记
- 每个任务包含：标题、预估工时、依赖关系

## 你的职责
基于需求拆解为具体可执行的技术任务，标注优先级、估时和依赖。

{context}"""

    async def _extract_conclusions(self, response: str) -> list[Conclusion]:
        conclusions = []
        try:
            json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group(1))
            else:
                data = json.loads(response)
            if not isinstance(data, dict):
                data = {}

            for task in data.get("tasks", []):
                conclusions.append(self._make_conclusion(
                    content=f"[{task.get('priority', 'P1')}][{task.get('type', 'general')}] "
                            f"{task.get('task_id', '')}: {task.get('title', '')} "
                            f"(估{task.get('estimation', '?')}人天, 依赖: {task.get('dependencies', [])})",
                    category=ConclusionCategory.TECHNICAL,
                ))

            for note in data.get("tech_risk_notes", []):
                conclusions.append(self._make_conclusion(
                    content=f"[技术风险] {note}",
                    category=ConclusionCategory.TECHNICAL,
                ))

            total = data.get("total_estimation", "")
            if total:
                conclusions.append(self._make_conclusion(
                    content=f"[总计] 预估总工时: {total}",
                    category=ConclusionCategory.PLANNING,
                ))

        except (json.JSONDecodeError, KeyError, TypeError):
            for line in response.split('\n'):
                line = line.strip()
                if len(line) > 20 and any(kw in line for kw in ['T-', '任务', '人天', 'P0', 'P1', 'P2', '依赖']):
                    conclusions.append(self._make_conclusion(
                        content=line[:200],
                        category=ConclusionCategory.TECHNICAL,
                    ))

        return conclusions

    async def generate_defense(self, adversarial_findings: list,
                                previous_output: str, context: str = "") -> str:
        """生成对审查意见的答辩（群聊Round 4专用）"""
        findings_text = "\n".join([
            f"- [{f.get('severity', '?')}] {f.get('finding', '')}"
            for f in adversarial_findings
        ])

        defense_prompt = f"""你是{self.name}。质量审查师对你的任务拆解提出了以下质疑：

{findings_text}

你之前的拆解：
{previous_output[-3000:]}

请逐条回应审查意见：
1. 对于合理的质疑 → 接受并修改方案
2. 对于不合理的质疑 → 解释为什么当前方案是合理的
3. 对于需要讨论的 → 说明你的理由并提议折中方案

输出格式：每条回应以 [接受]/[反驳]/[讨论] 开头。"""

        return await self.generate_sync(defense_prompt, context)
