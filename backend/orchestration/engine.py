"""
编排引擎 - 议题制会议模式

模拟真实会议：Clarifier(主持人) 先生成议程总表，然后逐类别、逐议题讨论。
每个议题内部：提出 → 分析 → 审查 → 答辩 → 达成共识，然后下一个议题。
"""
import json
import uuid
import re
from typing import AsyncGenerator, Optional

from config import MAX_DISCUSSION_LOOPS
from models.chat import SSEEvent
from models.context import (
    AgentRole, Conclusion, ConclusionCategory, RoundSummary, DiscussionState,
)
from context.manager import ContextManager
from context.distillation import DistillationEngine
from agents import ClarifierAgent, DecomposerAgent, ReviewerAgent, PlannerAgent
from llm.client import LLMClient


class OrchestrationEngine:
    """群聊编排引擎 — 议题制：议程总表 → 逐议题讨论 → 类别汇总 → 最终交付"""

    TOPICS_PER_TOPIC_MAX_ROUNDS = 4   # 每个议题最多辩论轮数
    SAFETY_LIMIT = 25                  # 全局安全上限

    def __init__(self, context_manager: ContextManager):
        self.ctx = context_manager
        self.distiller = DistillationEngine()
        self.agents = {
            AgentRole.CLARIFIER: ClarifierAgent(),
            AgentRole.DECOMPOSER: DecomposerAgent(),
            AgentRole.REVIEWER: ReviewerAgent(),
            AgentRole.PLANNER: PlannerAgent(),
        }

    async def run_pipeline(
        self, project_id: str, session_id: str,
        llm: LLMClient | None = None,
        corrections: list | None = None,
    ) -> AsyncGenerator[SSEEvent, None]:
        """议题制会议流：议程 → 逐类逐议题 → 汇总 → 交付"""
        ctx = self.ctx.get_project(project_id)
        if not ctx:
            yield SSEEvent(type="error", error=f"项目 {project_id} 不存在")
            return

        state = self.ctx.reset_discussion_state(project_id)
        correction_context = ""
        if corrections:
            for corr in corrections:
                self.ctx.add_correction(project_id, corr)
            correction_context = "\n".join([c.content for c in corrections])
            yield SSEEvent(type="system", content=f"📝 [修正] 已注入 {len(corrections)} 条人工修正")

        all_conclusions: list[Conclusion] = []

        # ===== Phase 0: 生成议程总表 =====
        yield SSEEvent(type="system", content="📋 [议程] 需求澄清师分析需求，生成议题总表...")
        agenda = await self._generate_agenda(ctx.original_requirement, correction_context)
        yield SSEEvent(type="agenda_created", agenda=agenda)

        cat_count = len(agenda.get("categories", []))
        total_topics = sum(len(c.get("topics", [])) for c in agenda.get("categories", []))
        yield SSEEvent(type="system",
            content=f"📋 [议程] 共 {cat_count} 个类别、{total_topics} 个议题，开始逐条讨论")

        # ===== Phase 1: 逐类别逐议题讨论 =====
        all_category_summaries = []
        global_speech_count = 0

        for cat_idx, category in enumerate(agenda.get("categories", [])):
            cat_name = category.get("name", f"类别{cat_idx+1}")
            topics = category.get("topics", [])

            yield SSEEvent(type="category_start",
                category_index=cat_idx, category_name=cat_name,
                topic_count=len(topics))

            category_conclusions = []

            for topic_idx, topic in enumerate(topics):
                topic_id = topic.get("id", f"topic-{cat_idx}-{topic_idx}")
                topic_name = topic.get("name", f"议题{topic_idx+1}")

                yield SSEEvent(type="topic_start",
                    topic_id=topic_id, topic_name=topic_name,
                    category_index=cat_idx, topic_index=topic_idx)

                # ---- 议题内部讨论 ----
                yield SSEEvent(type="system",
                    content=f"💬 [{cat_name}] 讨论「{topic_name}」({topic_idx+1}/{len(topics)})")
                conclusion_holder = [""]
                async for event in self._discuss_topic(
                    topic, cat_name, cat_idx, topic_idx,
                    all_conclusions, project_id, conclusion_holder,
                ):
                    yield event
                topic_conclusion = conclusion_holder[0]

                # 规划师对单议题做总结
                yield SSEEvent(type="agent_start", agent_role=AgentRole.PLANNER.value, round_number=topic_idx+1)
                planner_note = ""
                async for event in self.agents[AgentRole.PLANNER].generate_stream(
                    user_message=f"议题「{topic_name}」已达成共识：{topic_conclusion[:300]}。作为交付规划师，请总结本议题：1)交付物 2)验收标准 3)依赖项。100字内。", context=""
                ):
                    if event.type == "token": planner_note += (event.content or ""); yield event
                yield SSEEvent(type="agent_end", agent_role=AgentRole.PLANNER.value, content=planner_note[:300])

                yield SSEEvent(type="topic_resolved",
                    topic_id=topic_id, content=topic_conclusion,
                    topic_index=topic_idx)

                category_conclusions.append({
                    "topic_id": topic_id,
                    "topic_name": topic_name,
                    "conclusion": topic_conclusion,
                })

            # ---- 类别汇总 ----
            yield SSEEvent(type="system",
                content=f"📊 [汇总] 主持人正在总结「{cat_name}」类别...")
            summary = await self._summarize_category(cat_name, category_conclusions)
            yield SSEEvent(type="category_complete",
                category_index=cat_idx, category_name=cat_name,
                summary=summary, topic_count=len(topics))
            all_category_summaries.append({
                "category_name": cat_name,
                "summary": summary,
                "topics": category_conclusions,
            })

        # ===== Phase 2: Planner 最终交付 =====
        yield SSEEvent(type="system", content="📐 [最终] 所有类别讨论完毕，交付规划师生成最终报告...")
        yield SSEEvent(type="agent_start", agent_role=AgentRole.PLANNER.value,
                       round_number=global_speech_count + 1)

        # 实时流式输出 Planner 报告
        planner_prompt = self._build_final_prompt(
            ctx.original_requirement, all_category_summaries, all_conclusions)
        final_delivery = ""
        async for event in self.agents[AgentRole.PLANNER].generate_stream(
            user_message=planner_prompt, context=""
        ):
            if event.type == "token":
                final_delivery += (event.content or "")
                yield event
        # 收集 Planner 结论
        self._collect_conclusions(AgentRole.PLANNER, final_delivery, all_conclusions, project_id)
        yield SSEEvent(type="agent_end", agent_role=AgentRole.PLANNER.value,
                       content=final_delivery[:500])
        yield SSEEvent(type="discussion_complete", discussion_complete=True,
                       final_summary=final_delivery)

    # ========== Phase 0: 议程生成 ==========

    async def _generate_agenda(self, requirement: str, corrections: str = "") -> dict:
        """使用原始 LLM 生成议程（不经过 Agent system prompt，避免指令冲突）"""
        prompt = f"""你是一个会议主持人。根据以下项目需求，生成结构化讨论议程。

项目需求: {requirement[:2000]}
{('修正: ' + corrections[:500]) if corrections else ''}

输出纯JSON（不要markdown代码块，不要其他文字）:
{{"categories":[{{"name":"类别","topics":[{{"id":"t1","name":"具体议题"}}]}}]}}

要求: 3-4个类别，每类2-3个议题，议题名必须来自需求内容。"""

        full = ""
        # 直接用 LLM client，限制输出长度
        llm = self.agents[AgentRole.CLARIFIER]._llm
        messages = [
            {"role": "system", "content": "你是会议主持人。只输出JSON，不要任何其他文字。"},
            {"role": "user", "content": prompt},
        ]
        async for token in llm.chat_stream(messages, max_tokens=512):
            full += token

        # 提取 JSON - 更鲁棒的解析
        try:
            match = re.search(r'```(?:json)?\s*(.*?)\s*```', full, re.DOTALL)
            if match:
                data = json.loads(match.group(1))
            else:
                # 尝试找到第一个 { 到最后一个 }
                brace_start = full.find('{')
                brace_end = full.rfind('}')
                if brace_start >= 0 and brace_end > brace_start:
                    data = json.loads(full[brace_start:brace_end + 1])
                else:
                    raise ValueError("No JSON found")
            if isinstance(data, dict) and "categories" in data:
                return data
            raise ValueError("Invalid agenda structure")
        except (json.JSONDecodeError, KeyError, TypeError, ValueError):
            return {
                "categories": [
                    {"name": "功能需求分析", "topics": [
                        {"id": "topic-0", "name": "核心功能点与用户场景"},
                        {"id": "topic-1", "name": "功能边界与性能要求"},
                    ]},
                    {"name": "技术实现与质量", "topics": [
                        {"id": "topic-2", "name": "技术方案与架构设计"},
                        {"id": "topic-3", "name": "验收标准与风险识别"},
                    ]},
                ]
            }

    # ========== Phase 1: 议题讨论 ==========

    async def _discuss_topic(
        self, topic: dict, category_name: str,
        cat_idx: int, topic_idx: int,
        all_conclusions: list, project_id: str,
        conclusion_holder: list,
    ):
        """快速议题讨论：Clarifier + Decomposer 各一句话，不设 Reviewer"""
        topic_name = topic.get("name", "")

        # Round 1: Clarifier 提出
        yield SSEEvent(type="agent_start", agent_role=AgentRole.CLARIFIER.value, round_number=topic_idx+1)
        t1 = ""
        async for event in self.agents[AgentRole.CLARIFIER].generate_stream(
            user_message=f"议题「{topic_name}」({category_name})。你是需求澄清师，请分析核心需求点和关键约束。200字内。", context=""
        ):
            if event.type == "token": t1 += (event.content or ""); yield event
            elif event.type == "conclusion" and event.conclusion: all_conclusions.append(Conclusion(**event.conclusion))
        yield SSEEvent(type="agent_end", agent_role=AgentRole.CLARIFIER.value, content=t1[:300])
        self._collect_conclusions(AgentRole.CLARIFIER, t1, all_conclusions, project_id)

        # Round 2: Decomposer 技术拆解
        yield SSEEvent(type="agent_start", agent_role=AgentRole.DECOMPOSER.value, round_number=topic_idx+1)
        t2 = ""
        async for event in self.agents[AgentRole.DECOMPOSER].generate_stream(
            user_message=f"议题「{topic_name}」。澄清师: {t1[:300]}。你是技术拆解师，请给出技术方案和实现路径。200字内。", context=""
        ):
            if event.type == "token": t2 += (event.content or ""); yield event
            elif event.type == "conclusion" and event.conclusion: all_conclusions.append(Conclusion(**event.conclusion))
        yield SSEEvent(type="agent_end", agent_role=AgentRole.DECOMPOSER.value, content=t2[:300])
        self._collect_conclusions(AgentRole.DECOMPOSER, t2, all_conclusions, project_id)

        # Round 3+: Reviewer ↔ Decomposer 对抗循环
        review_round = 0
        max_review_rounds = 3
        last_decomposer = t2
        while review_round < max_review_rounds:
            review_round += 1
            # Reviewer 审查
            yield SSEEvent(type="agent_start", agent_role=AgentRole.REVIEWER.value, round_number=topic_idx+1)
            reviewer_text = ""
            async for event in self.agents[AgentRole.REVIEWER].generate_stream(
                user_message=f"议题「{topic_name}」。澄清师:{t1[:200]}。拆解师最新方案:{last_decomposer[:300]}。你是质量审查师(第{review_round}轮)，严格挑刺，找出漏洞或遗漏。如无问题请明确说'无进一步异议'。150字内。", context=""
            ):
                if event.type == "token": reviewer_text += (event.content or ""); yield event
                elif event.type == "conclusion" and event.conclusion: all_conclusions.append(Conclusion(**event.conclusion))
            yield SSEEvent(type="agent_end", agent_role=AgentRole.REVIEWER.value, content=reviewer_text[:300])
            self._collect_conclusions(AgentRole.REVIEWER, reviewer_text, all_conclusions, project_id)
            findings = self._extract_adversarial_findings(reviewer_text)
            for f in findings:
                yield SSEEvent(type="adversarial_finding", agent_role=AgentRole.REVIEWER.value, adversarial_finding=f)

            # 判断是否结束对抗
            no_issue_markers = ['无进一步异议', '没有问题了', '无异议', '通过', '无需修改']
            if any(m in reviewer_text for m in no_issue_markers) and not findings:
                yield SSEEvent(type="system", content=f"✅ 审查师第{review_round}轮确认无问题，议题达成共识")
                break

            # Decomposer 回应/修改
            yield SSEEvent(type="system", content=f"⚔️ 审查师第{review_round}轮发现问题，拆解师回应中...")
            yield SSEEvent(type="agent_start", agent_role=AgentRole.DECOMPOSER.value, round_number=topic_idx+1)
            defense_text = ""
            async for event in self.agents[AgentRole.DECOMPOSER].generate_stream(
                user_message=f"审查师对议题「{topic_name}」提出意见: {reviewer_text[:300]}。请逐条回应或修改方案。150字内。", context=""
            ):
                if event.type == "token": defense_text += (event.content or ""); yield event
                elif event.type == "conclusion" and event.conclusion: all_conclusions.append(Conclusion(**event.conclusion))
            yield SSEEvent(type="agent_end", agent_role=AgentRole.DECOMPOSER.value, content=defense_text[:300])
            self._collect_conclusions(AgentRole.DECOMPOSER, defense_text, all_conclusions, project_id)
            last_decomposer = defense_text

        conclusion_holder[0] = f"{topic_name}\n澄清师: {t1[:200]}\n拆解师最终方案: {last_decomposer[:200]}\n审查师: {reviewer_text[:200]}"

    def _synthesize_topic_conclusion(self, topic_name: str,
                                      outputs: list[tuple[AgentRole, str]]) -> str:
        """从议题的发言记录中提取结论摘要"""
        parts = [f"## {topic_name}"]
        for role, text in outputs:
            parts.append(f"**{self._agent_name(role)}**: {text[:200]}")
        parts.append(f"**结论**: 以上意见已充分讨论，各方达成共识。")
        return "\n\n".join(parts)

    async def _summarize_category(self, cat_name: str,
                                   topic_results: list[dict]) -> str:
        """Planner 汇总当前类别的所有议题结论"""
        topics_text = "\n\n".join([
            f"### {t['topic_name']}\n{t['conclusion'][:500]}"
            for t in topic_results
        ])
        prompt = f"""类别「{cat_name}」的{len(topic_results)}个议题已讨论完毕。

各议题结论:
{topics_text}

你是交付规划师，请汇总本类别：1)核心结论 2)各议题关联 3)后续关注点。300字内。"""

        full = ""
        async for event in self.agents[AgentRole.PLANNER].generate_stream(user_message=prompt, context=""):
            if event.type == "token":
                full += (event.content or "")
        return full

    # ========== Phase 2: 最终交付 ==========

    def _build_final_prompt(self, requirement: str,
                            category_summaries: list[dict],
                            all_conclusions: list[Conclusion]) -> str:
        """构建 Planner 最终交付的 prompt"""
        summaries_text = "\n\n".join([
            f"## {cs['category_name']}\n{cs['summary'][:800]}"
            for cs in category_summaries
        ])
        conclusions_text = "\n".join([
            f"- [{c.category.value}] {c.content[:200]}"
            for c in all_conclusions[-20:]
        ])

        return f"""## 原始需求
{requirement}

## 各类别讨论汇总
{summaries_text}

## 已确认结论
{conclusions_text}

你是交付规划师。所有类别已讨论完毕，请综合生成最终交付包，包含：
1. **功能清单**：确认的功能点列表
2. **技术方案**：推荐的技术架构
3. **开发任务**：按P0/P1/P2优先级的任务拆解
4. **验收标准**：可执行的验收检查项
5. **风险矩阵**：识别的风险及缓解措施

请输出完整的、结构化的交付文档。"""

    # ========== 复用辅助方法 ==========

    def _collect_conclusions(self, role: AgentRole, response: str,
                             all_conclusions: list, project_id: str):
        """从 Agent 响应中收集结论 — 匹配自然语言段落"""
        # 按段落分割，提取实质性内容
        paragraphs = [p.strip() for p in response.split('\n\n') if len(p.strip()) > 20]
        if not paragraphs:
            paragraphs = [l.strip() for l in response.split('\n') if len(l.strip()) > 20]

        count = 0
        for para in paragraphs[:8]:
            # 跳过明显的非结论内容
            if any(skip in para for skip in ['```', 'http', '**提示**', '注意：以下']):
                continue
            # 提取关键句子（带emoji标记的或足够长的行）
            lines = [l.strip() for l in para.split('\n') if len(l.strip()) > 12]
            for line in lines[:3]:
                # 只要是有实质内容的行就收集
                clean = line.lstrip('📌✅⚠🔍🎯📋🔴🟠🟡📦📊📎🎉💡🔧🔒⚡🧪🏗️🎨📝🚀💎📖🎬⛓️-•· ').strip()
                if len(clean) > 15:
                    c = Conclusion(
                        id=f"conc-{uuid.uuid4().hex[:8]}",
                        content=clean[:250],
                        source_agent=role,
                        source_mode="group",
                        category=self._guess_category(role),
                    )
                    all_conclusions.append(c)
                    self.ctx.add_public_conclusion(project_id, c)
                    count += 1
                    if count >= 5:
                        break
            if count >= 5:
                break

    @staticmethod
    def _guess_category(role: AgentRole) -> ConclusionCategory:
        return {
            AgentRole.CLARIFIER: ConclusionCategory.FUNCTIONAL,
            AgentRole.DECOMPOSER: ConclusionCategory.TECHNICAL,
            AgentRole.REVIEWER: ConclusionCategory.QUALITY,
            AgentRole.PLANNER: ConclusionCategory.PLANNING,
        }.get(role, ConclusionCategory.FUNCTIONAL)

    def _extract_adversarial_findings(self, reviewer_output: str) -> list[dict]:
        """从 Reviewer 输出提取对抗发现"""
        findings = []
        try:
            match = re.search(r'```json\s*(.*?)\s*```', reviewer_output, re.DOTALL)
            if match:
                data = json.loads(match.group(1))
                for f in data.get("adversarial_findings", []):
                    findings.append({
                        "id": f.get("id", f"adv-{len(findings)}"),
                        "target": f.get("target", ""),
                        "severity": f.get("severity", "major"),
                        "finding": f.get("finding", ""),
                        "suggestion": f.get("suggestion", ""),
                        "status": "open",
                    })
        except (json.JSONDecodeError, KeyError, TypeError):
            pass
        return findings

    @staticmethod
    def _agent_name(role: AgentRole) -> str:
        return {
            AgentRole.CLARIFIER: "需求澄清师",
            AgentRole.DECOMPOSER: "技术拆解师",
            AgentRole.REVIEWER: "质量审查师",
            AgentRole.PLANNER: "交付规划师",
        }.get(role, "Agent")

    @staticmethod
    def _chunk_text(text: str, size: int = 20):
        """将文本按 size 字符分块"""
        for i in range(0, len(text), size):
            yield text[i:i + size]
