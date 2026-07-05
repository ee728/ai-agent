"""
交付规划师 Agent - 综合输出、完整性判断、交付包生成
"""
import json
import re
from typing import AsyncGenerator

from .base import BaseAgent
from models.context import AgentRole, Conclusion, ConclusionCategory
from models.chat import SSEEvent


class PlannerAgent(BaseAgent):
    """交付规划师 - 综合型"""

    def __init__(self):
        super().__init__(AgentRole.PLANNER)

    def build_system_prompt(self, context: str = "") -> str:
        is_one_on_one = "1v1" in context
        if is_one_on_one:
            return f"""你是{self.name}，{self.personality}。

你是用户的项目顾问。直接回答用户的问题，给出专业的项目管理建议。
- 使用清晰的中文段落和列表
- 不要使用编号前缀
- 简洁、有用、直接

{context}"""

        return f"""你是{self.name}，{self.personality}。你是讨论的"收尾人"。

## 输出规则
- 使用清晰的中文段落和列表
- 不要使用FP-xxx、T-xxx、AC-xxx等编号前缀
- 不要输出JSON

## 输出结构
### 📦 最终交付包
1. **项目概述**：一段话概括
2. **核心功能清单**：列出确认的功能（用自然语言）
3. **技术方案概要**：推荐方案
4. **开发任务**：按优先级分组的任务列表（每项含标题、估时、依赖）
5. **验收标准**：可量化的验收检查项
6. **风险与缓解**：识别的风险及应对措施

{context}"""

    async def judge_completeness(self, all_round_summaries: list[str],
                                   all_conclusions: list[Conclusion],
                                   adversarial_findings: list = None) -> dict:
        """判断讨论是否已经完整"""
        context = f"""
## 已完成的讨论轮次总结
{chr(10).join(all_round_summaries)}

## 已确认的结论
{chr(10).join([f'- [{c.category.value}] {c.content[:200]}' for c in all_conclusions])}

## 未解决的对抗发现
{chr(10).join([f'- [{f.get("severity", "?")}] {f.get("finding", "")}' for f in (adversarial_findings or [])])}

请判断：当前讨论是否已形成完整、可执行的交付方案？如果还不完整，请指定接下来需要哪个Agent补充发言。
"""

        response = await self.generate_sync(context, "")
        return self._parse_judgment(response)

    def _parse_judgment(self, response: str) -> dict:
        """解析完整性判断结果"""
        try:
            json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            return json.loads(response)
        except (json.JSONDecodeError, KeyError, TypeError):
            return {
                "discussion_complete": True,  # 解析失败默认视为完成（避免死循环）
                "completeness_reason": "自动判定：无法解析完整性结果，默认完成",
                "next_speaker_if_incomplete": None,
                "missing_items": [],
                "delivery_package": {"summary": response[:500]},
            }

    async def generate_final_delivery(self, all_context: str) -> str:
        """生成最终交付包的详细描述"""
        prompt = f"""你是{self.name}。讨论已结束，请生成最终的完整交付包。

{all_context}

请用中文生成以下内容的详细版本（不要JSON，用自然段落+列表）：

## 一、项目概述
（200字概述）

## 二、开发任务清单
（按P0/P1/P2分组列出所有任务，每项含：任务ID、标题、类型、估时、依赖）

## 三、验收标准
（逐条列出，每条可量化）

## 四、风险矩阵
🔴 高风险 (Critical)
🟠 中等风险 (Major)
🟡 低风险 (Minor)

## 五、测试计划概要
（边界用例和测试策略）

## 六、下一步行动建议
（建议的开发排期和里程碑）"""

        return await self.generate_sync(prompt, "")
