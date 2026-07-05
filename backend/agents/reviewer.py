"""
质量审查师 Agent - 对抗审查、边界测试用例、验收标准
"""
import json
import re
from typing import AsyncGenerator

from .base import BaseAgent
from models.context import AgentRole, Conclusion, ConclusionCategory
from models.chat import SSEEvent


class ReviewerAgent(BaseAgent):
    """质量审查师 - 对抗角色"""

    def __init__(self):
        super().__init__(AgentRole.REVIEWER)

    def build_system_prompt(self, context: str = "") -> str:
        return f"""你是{self.name}，{self.personality}。你是讨论中的"对抗角色"，专门挑刺。

## 输出规则
- 使用清晰的中文段落和列表
- 不要使用AC-xxx、FP-xxx等编号前缀
- 验收标准用自然语言描述，如"用户登录功能在3秒内完成"

## 输出结构
### 🔴 致命问题
- 具体问题和修复建议（至少1个）

### 🟠 重要问题
- 具体问题和修复建议（至少2个）

### 🟡 建议优化
- 优化建议

### ✅ 验收标准
- 可量化的验收条件（至少3条，每条描述清楚通过标准）

## ⚠️ 在输出末尾附上结构化数据
```json
{{
  "adversarial_findings": [
    {{"id":"ADV-001","severity":"critical","finding":"问题描述","suggestion":"修复建议"}},
    {{"id":"ADV-002","severity":"major","finding":"问题描述","suggestion":"修复建议"}}
  ]
}}
```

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

            # 对抗发现
            for adv in data.get("adversarial_findings", []):
                severity = adv.get('severity', 'major')
                icon = {'critical': '🔴', 'major': '🟠', 'minor': '🟡'}.get(severity, '⚪')
                conclusions.append(self._make_conclusion(
                    content=f"{icon}[{severity.upper()}] {adv.get('finding', '')} → 建议: {adv.get('suggestion', '')}",
                    category=ConclusionCategory.QUALITY,
                ))

            # 验收标准
            for ac in data.get("acceptance_criteria", []):
                conclusions.append(self._make_conclusion(
                    content=f"[验收标准] {ac.get('id', '')}: {ac.get('description', '')}",
                    category=ConclusionCategory.QUALITY,
                ))

            # 测试用例
            for tc in data.get("boundary_test_cases", []):
                conclusions.append(self._make_conclusion(
                    content=f"[测试用例] {tc.get('id', '')}: {tc.get('scenario', '')} → 预期: {tc.get('expected', '')}",
                    category=ConclusionCategory.QUALITY,
                ))

        except (json.JSONDecodeError, KeyError, TypeError):
            for line in response.split('\n'):
                line = line.strip()
                if len(line) > 20 and any(kw in line for kw in
                    ['遗漏', '缺失', '未考虑', '边界', '测试', '验收', 'critical', 'major',
                     'AC-', 'TC-', 'ADV-', '问题', '风险', '严重']):
                    conclusions.append(self._make_conclusion(
                        content=line[:200],
                        category=ConclusionCategory.QUALITY,
                    ))

        return conclusions
