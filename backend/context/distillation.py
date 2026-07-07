"""
上下文蒸馏引擎
当上下文超过阈值（200K tokens）或每轮讨论结束后，将原始对话提炼为结构化摘要
"""
import json
from typing import Optional

from llm.client import LLMClient, get_llm_client as _get_cached
from llm.settings import get_settings
from models.context import AgentRole, RoundSummary


class DistillationEngine:
    """上下文蒸馏"""

    def __init__(self):
        self._llm: LLMClient | None = None

    def get_llm(self) -> LLMClient:
        """按 settings 懒获取 LLMClient；key 未配置时抛异常"""
        if self._llm is not None:
            return self._llm
        s = get_settings()
        if not s.is_configured():
            raise RuntimeError('LLM API key not configured. Set it via the UI settings panel.')
        self._llm = _get_cached(api_key=s.api_key, base_url=s.base_url, model=s.model)
        return self._llm

    def bind_llm(self, llm: LLMClient) -> None:
        """路由层直接注入 LLMClient"""
        self._llm = llm

    async def distill_round(
        self,
        round_number: int,
        speaker: AgentRole,
        raw_conversation: str,
        previous_conclusions: list[str] | None = None,
    ) -> RoundSummary:
        """
        将一轮讨论的原始对话蒸馏为结构化摘要

        输入：原始对话记录（可能50K-200K tokens）
        输出：RoundSummary（约2K-5K tokens）
        """
        prev = "\n".join([f"- {c}" for c in (previous_conclusions or [])])

        prompt = f"""你是一个上下文压缩专家。请将以下群聊讨论记录压缩为结构化摘要。

## 之前已确认的结论（不需要重复）
{prev or "（无）"}

## 本轮发言（{speaker.value}的讨论记录）
{raw_conversation[-8000:]}  # 取最后8000字符

## 请输出以下JSON格式的摘要：
```json
{{
  "confirmed_new_conclusions": ["本轮新确认的结论1", "结论2"],
  "pending_topics": ["尚未达成一致的议题"],
  "key_knowledge": "本轮贡献的关键知识点（技术细节、决策理由等，300字以内）",
  "action_items": ["后续需要跟进的行动项"]
}}
```"""
        try:
            response = await self.get_llm().chat_with_system(
                "你是一个专业的技术文档压缩助手。请严格按照JSON格式输出。",
                prompt,
            )
            # 解析JSON
            data = self._parse_json(response)
        except Exception:
            data = {
                "confirmed_new_conclusions": [],
                "pending_topics": [],
                "key_knowledge": raw_conversation[-500:],
                "action_items": [],
            }

        raw_tokens = len(raw_conversation) // 2
        distilled_tokens = len(json.dumps(data, ensure_ascii=False)) // 2

        return RoundSummary(
            round_number=round_number,
            speaker_agent=speaker,
            confirmed_conclusions=data.get("confirmed_new_conclusions", []),
            pending_topics=data.get("pending_topics", []),
            agent_knowledge_summary=data.get("key_knowledge", ""),
            raw_token_count=raw_tokens,
            distilled_token_count=distilled_tokens,
        )

    async def distill_full_context(
        self,
        raw_context: str,
    ) -> dict:
        """
        全量上下文蒸馏（当超过200K tokens时触发）
        输出：各Agent专有知识 + 公开知识 + 已确认结论 + 待讨论事项
        """
        prompt = f"""你是一个上下文压缩专家。当前对话上下文过长，需要压缩。

## 原始上下文（最后部分）
{raw_context[-12000:]}

## 请将以上内容提炼为以下JSON结构：
```json
{{
  "confirmed_conclusions": ["不可变的已确认结论"],
  "pending_topics": ["待讨论的议题"],
  "agent_knowledge": {{
    "clarifier": "澄清师贡献的知识摘要",
    "decomposer": "拆解师贡献的知识摘要",
    "reviewer": "审查师贡献的知识摘要",
    "planner": "规划师贡献的知识摘要"
  }},
  "public_knowledge": ["所有Agent共享的领域知识"],
  "project_memory": "需要长期保留的项目记忆（关键决策等）"
}}
```"""
        try:
            response = await self.get_llm().chat_with_system(
                "你是一个专业的技术文档压缩助手。请严格按照JSON格式输出。",
                prompt,
            )
            return self._parse_json(response)
        except Exception:
            return {
                "confirmed_conclusions": [],
                "pending_topics": [],
                "agent_knowledge": {},
                "public_knowledge": [],
                "project_memory": "",
            }

    def _parse_json(self, text: str) -> dict:
        """从文本中提取JSON"""
        import re
        try:
            # 尝试提取```json块
            match = re.search(r'```json\s*(.*?)\s*```', text, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            return json.loads(text)
        except (json.JSONDecodeError, KeyError, TypeError):
            return {}
