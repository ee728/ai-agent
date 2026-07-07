"""
BaseAgent - 所有Agent的基类
处理LLM调用、流式生成、结论抽取、RAG增强
"""
import uuid
from typing import AsyncGenerator, Optional
from datetime import datetime

from config import AGENT_IDENTITIES
from models.context import AgentRole, Conclusion, ConclusionCategory
from models.chat import SSEEvent


class BaseAgent:
    """Agent基类"""

    def __init__(self, role: AgentRole):
        identity = AGENT_IDENTITIES[role.value]
        self.role = role
        self.name = identity["name"]
        self.short_name = identity["short_name"]
        self.avatar_icon = identity["avatar_icon"]
        self.primary_color = identity["primary_color"]
        self.personality = identity["personality"]
        self.stance = identity["stance"]
        self.model = identity["model"]
        self.welcome_message = identity["welcome_message"]
        self.placeholder = identity["placeholder"]
        self._llm = None  # type: ignore[assignment]  # 懒加载；首次调用 get_llm() 时注入
        self._retriever = None  # 延迟注入

    def get_llm(self, api_key: str, base_url: Optional[str] = None, model: Optional[str] = None):
        """按 api_key 懒获取 LLMClient；key 变化时自动换实例"""
        from llm.client import get_llm_client  # lazy import 避免循环依赖
        if self._llm is None or self._llm.api_key != api_key:
            self._llm = get_llm_client(api_key=api_key, base_url=base_url, model=model)


    def bind_llm(self, llm_client) -> None:
        """路由层在请求开始时直接注入 LLMClient 实例；优先于 get_llm() 的按 key 缓存路径"""
        self._llm = llm_client

    @property
    def retriever(self):
        return self._retriever

    def set_retriever(self, retriever):
        """注入RAG检索器"""
        self._retriever = retriever

    def build_system_prompt(self, context: str = "") -> str:
        """构建系统提示词（子类覆写）"""
        return f"""你是{self.name}，{self.personality}。

当前上下文信息：
{context}

请基于以上信息，以{self.name}的身份进行专业分析。
注意：输出要有结构、有条理，具体而不要笼统。"""

    async def generate_stream(
        self,
        user_message: str,
        context: str = "",
        conversation_history: list[dict] | None = None,
    ) -> AsyncGenerator[SSEEvent, None]:
        """流式生成回复，产出SSE事件"""
        system_prompt = self.build_system_prompt(context)

        messages = [{"role": "system", "content": system_prompt}]
        if conversation_history:
            messages.extend(conversation_history)
        messages.append({"role": "user", "content": user_message})

        # 发送 agent_start 事件
        yield SSEEvent(
            type="agent_start",
            agent_role=self.role.value,
        )

        full_response = ""
        try:
            async for token in self._llm.chat_stream(messages, model=self.model):
                full_response += token
                # 流式输出时也过滤掉JSON起止符
                yield SSEEvent(
                    type="token",
                    agent_role=self.role.value,
                    content=self._sanitize_token(token, full_response),
                )
        except Exception as e:
            yield SSEEvent(
                type="error",
                agent_role=self.role.value,
                error=str(e),
            )
            return

        # === 抽取结构化结论 ===
        conclusions = await self._extract_conclusions(full_response)

        # 逐个发送结论（前端渲染为卡片）
        for c in conclusions:
            yield SSEEvent(
                type="conclusion",
                agent_role=self.role.value,
                conclusion=c.model_dump(),
            )

        # 发送精炼后的纯文本摘要（非阻塞，用正则提取精华句）
        summary = self._quick_summary(full_response)

        # 发送 agent_end
        yield SSEEvent(
            type="agent_end",
            agent_role=self.role.value,
            content=summary,
        )

    async def generate_sync(self, user_message: str, context: str = "",
                            conversation_history: list[dict] | None = None) -> str:
        """非流式生成（用于内部调用）"""
        system_prompt = self.build_system_prompt(context)
        messages = [{"role": "system", "content": system_prompt}]
        if conversation_history:
            messages.extend(conversation_history)
        messages.append({"role": "user", "content": user_message})
        return await self._llm.chat(messages, model=self.model)

    async def _extract_conclusions(self, response: str) -> list[Conclusion]:
        """从回复中抽取结构化结论（子类可覆写）"""
        return []

    def _make_conclusion(self, content: str,
                         category: ConclusionCategory = ConclusionCategory.FUNCTIONAL) -> Conclusion:
        """快捷创建结论"""
        return Conclusion(
            id=f"conc-{uuid.uuid4().hex[:8]}",
            content=content,
            source_agent=self.role,
            source_mode="group",
            category=category,
        )

    # 正在接收JSON块中，需要跳过
    _in_json_block: bool = False
    _in_code_block: bool = False

    def _sanitize_token(self, token: str, full_response: str) -> str:
        """流式输出时过滤JSON和代码块token"""
        import re
        # 检测进入/退出代码块
        if token.strip().startswith('```'):
            self._in_code_block = not self._in_code_block
            return ''  # 不输出代码块标记
        if self._in_code_block:
            return ''
        # 检测纯JSON行
        if re.match(r'^\s*[\[\{"]', token) and not re.match(r'^\s*(###|📌|✅|⚠|🔍|🎯|📋|🔴|🟠|🟡|📦|📊|📎)', token):
            return ''
        return token

    def _quick_summary(self, text: str) -> str:
        """快速提取精华摘要（正则，不调LLM，不阻塞）"""
        import re
        lines = text.strip().split('\n')
        summary_lines = []
        for line in lines:
            line = line.strip()
            if not line: continue
            # 收集有实质内容的行：emoji开头、包含关键标记、列表项
            if (re.match(r'^[📌✅⚠🔍🎯📋🔴🟠🟡📦📊📎🎉💡🔗]', line) or
                re.match(r'^[-*]\s*\*\*', line) or
                re.match(r'^#{1,3}\s', line) or
                '**' in line):
                summary_lines.append(line)
        if not summary_lines:
            # 退而求其次：取前10行
            summary_lines = lines[:10]
        return '\n'.join(summary_lines[:15])

    async def _refine_output(self, raw: str) -> str:
        """对Agent原始输出进行精炼加工，生成用户可读的、有视觉效果的版本"""
        if len(raw) < 200:
            return raw  # 太短不需要精炼

        prompt = f"""你是内容精炼专家。请将以下技术分析内容加工为用户可读的精华版本。

## 精炼规则
1. **保留所有关键信息**：功能点、任务数、工时、风险等级、验收标准、具体数据
2. **删除冗余**：去掉重复分析过程、客套话、过长的解释
3. **视觉结构化**：
   - 用标题和分隔线组织段落
   - 关键数字加粗
   - 风险用 🟢🟡🟠🔴 标记
   - 优先级用文字描述（如"核心/重要/可延后"）
4. **紧凑**：总量控制在原文40-60%，每要点不超过2行
5. **格式**：使用Markdown风格（标题、列表、加粗），但不要代码块

## 原始内容
{raw[:5000]}

## 请输出精炼版本（直接输出，不要加任何解释前缀）"""

        try:
            refined = await self._llm.chat_with_system(
                "你是内容精炼专家。直接输出精炼结果，不要加任何前缀说明。",
                prompt,
            )
            # 清理可能残留的代码块标记
            import re
            refined = re.sub(r'```[\s\S]*?```', '', refined)
            refined = re.sub(r'```', '', refined)
            return refined.strip() or raw  # 如果精炼失败，返回原文
        except Exception:
            return raw  # 精炼失败，返回原文

    def sanitize_response(self, text: str) -> str:
        """完整响应后强制清洗：移除所有JSON、代码块、调试痕迹"""
        import re
        # 1. 移除 ```json...``` 和 ```...``` 代码块
        text = re.sub(r'```[\s\S]*?```', '', text)
        # 2. 移除残留的 ``` 标记
        text = re.sub(r'```', '', text)
        # 3. 移除完整的JSON对象 {..."key": "value"...}
        text = re.sub(r'\{\s*\n?\s*"[^"]+"\s*:\s*[^\}]*\}[,\n]*', '', text)
        # 4. 移除纯JSON数组行
        text = re.sub(r'^\s*[\[\]\{\}]\s*$', '', text, flags=re.MULTILINE)
        # 5. 移除 <!--think--> 标记（如果有的话）
        text = re.sub(r'<!--/?think-->', '', text)
        # 6. 清理多余空行
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    async def _rag_augment(self, query: str, k: int = 5) -> str:
        """RAG增强：检索相关知识"""
        if self._retriever is None:
            return ""
        try:
            results = self._retriever.retrieve(
                collection_names=["business_domain", "tech_components",
                                  "ac_templates", "risk_checklist"],
                query=query,
                k=k,
            )
            if not results:
                return ""
            parts = ["\n【相关知识库参考】\n"]
            for r in results:
                parts.append(f"- [{r.get('type', 'ref')}] {r.get('content', '')[:300]}")
            return "\n".join(parts)
        except Exception:
            return ""
