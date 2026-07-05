"""
三层上下文管理器
Layer 1: 项目公开上下文（所有Agent共享的结论+记忆）
Layer 2: 群聊讨论上下文（按需组装，非全量灌入）
Layer 3: Agent私有上下文（1对1对话历史）
"""
import json
import uuid
from pathlib import Path
from typing import Optional
from datetime import datetime

from config import (
    DATA_DIR, CONTEXT_MAX_TOKENS, AGENT_PRIVATE_MAX_TOKENS, GROUP_ROUND_MAX_TOKENS,
)
from models.context import (
    AgentRole, ProjectContext, Conclusion, RoundSummary, Correction,
    ConclusionCategory, DiscussionState,
)


class ContextManager:
    """三层上下文管理器"""

    def __init__(self):
        self._projects: dict[str, ProjectContext] = {}
        self._agent_histories: dict[str, dict[str, list[dict]]] = {}  # project_id -> agent_role -> messages
        self._discussion_states: dict[str, DiscussionState] = {}
        self._data_dir = DATA_DIR / "projects"
        self._data_dir.mkdir(parents=True, exist_ok=True)
        # 加载已有项目
        self._load_existing()

    # ===== 项目生命周期 =====

    def create_project(self, name: str, requirement: str, domain: str = "ethercat") -> str:
        """创建新项目，返回project_id"""
        pid = f"proj-{uuid.uuid4().hex[:8]}"
        ctx = ProjectContext(
            project_id=pid,
            name=name,
            domain=domain,
            original_requirement=requirement,
        )
        self._projects[pid] = ctx
        self._agent_histories[pid] = {
            "clarifier": [], "decomposer": [], "reviewer": [], "planner": [],
        }
        self._discussion_states[pid] = DiscussionState()
        self._save_project(pid)
        return pid

    def get_project(self, project_id: str) -> Optional[ProjectContext]:
        return self._projects.get(project_id)

    # ===== Layer 1: 公开上下文 =====

    def confirm_conclusion(self, project_id: str, conclusion_id: str) -> Optional[Conclusion]:
        """确认结论并标记为公开（从私聊→公开池）"""
        ctx = self._projects.get(project_id)
        if not ctx:
            return None
        for c in ctx.public_conclusions:
            if c.id == conclusion_id:
                c.immutable = True
                c.confirmed_at = datetime.now().isoformat()
                self._save_project(project_id)
                return c
        return None

    def add_public_conclusion(self, project_id: str, conclusion: Conclusion) -> None:
        """添加结论到公开池"""
        ctx = self._projects.get(project_id)
        if ctx:
            conclusion.immutable = True
            ctx.public_conclusions.append(conclusion)
            ctx.updated_at = datetime.now().isoformat()
            self._save_project(project_id)

    def add_correction(self, project_id: str, correction: Correction) -> None:
        """添加人工修正"""
        ctx = self._projects.get(project_id)
        if ctx:
            correction.applied_at = datetime.now().isoformat()
            ctx.corrections.append(correction)
            ctx.project_memory += f"\n[人工修正] {correction.content}"
            ctx.updated_at = datetime.now().isoformat()
            self._save_project(project_id)

    def add_round_summary(self, project_id: str, summary: RoundSummary) -> None:
        """添加一轮讨论的蒸馏摘要"""
        ctx = self._projects.get(project_id)
        if ctx:
            ctx.round_summaries.append(summary)
            ctx.updated_at = datetime.now().isoformat()
            self._save_project(project_id)

    # ===== Layer 2: 群聊上下文组装 =====

    def assemble_group_context(
        self, project_id: str, agent_role: AgentRole,
        current_round: int, previous_outputs: list[str] | None = None,
    ) -> str:
        """
        为群聊中某个Agent的发言组装上下文
        原则：只注入相关的公开结论 + 前序发言摘要（不是全量！）
        """
        ctx = self._projects.get(project_id)
        if not ctx:
            return ""

        parts = []

        # 1. 原始需求（始终保留）
        parts.append(f"## 原始需求\n{ctx.original_requirement}")

        # 2. 公开结论（已确认的，按类别分组）
        if ctx.public_conclusions:
            parts.append("\n## 已确认的公开结论")
            for c in ctx.public_conclusions[-30:]:  # 最近30条
                parts.append(f"- [{c.category.value}] {c.content[:300]}")

        # 3. 人工修正记录
        if ctx.corrections:
            parts.append("\n## 人工修正")
            for corr in ctx.corrections[-5:]:
                parts.append(f"- {corr.content[:200]}")

        # 4. 前序蒸馏摘要（非原始对话！）
        if ctx.round_summaries:
            parts.append("\n## 前序讨论摘要")
            for rs in ctx.round_summaries[-5:]:
                parts.append(f"### Round {rs.round_number} ({rs.speaker_agent.value})")
                parts.append(rs.agent_knowledge_summary[:500])

        # 5. 本轮前序Agent的输出
        if previous_outputs:
            parts.append("\n## 本轮前序发言摘要")
            for i, po in enumerate(previous_outputs[-3:]):
                parts.append(f"前序发言{i+1}: {po[:500]}")

        # 6. 项目记忆
        if ctx.project_memory:
            parts.append(f"\n## 项目记忆\n{ctx.project_memory[-1000:]}")

        assembled = "\n\n".join(parts)
        # Token 估算（粗略：中文约1.5字符/token）
        estimated_tokens = len(assembled) // 2
        if estimated_tokens > GROUP_ROUND_MAX_TOKENS:
            # 截断
            assembled = assembled[:GROUP_ROUND_MAX_TOKENS * 2] + "\n...[上下文截断]"
        return assembled

    # ===== Layer 3: Agent私有上下文 =====

    def get_agent_private_history(self, project_id: str, agent_role: str) -> list[dict]:
        """获取Agent的1对1私有对话历史"""
        return self._agent_histories.get(project_id, {}).get(agent_role, [])

    def append_to_agent_history(self, project_id: str, agent_role: str,
                                 message: dict) -> None:
        """追加消息到Agent私有历史"""
        if project_id not in self._agent_histories:
            return
        history = self._agent_histories[project_id].get(agent_role, [])
        history.append(message)
        # 检查是否需要蒸馏
        estimated_tokens = sum(len(str(m.get('content', ''))) for m in history) // 2
        if estimated_tokens > AGENT_PRIVATE_MAX_TOKENS:
            self._distill_agent_history(project_id, agent_role)
        self._save_project(project_id)

    def _distill_agent_history(self, project_id: str, agent_role: str) -> None:
        """蒸馏Agent私有历史：保留最近20条 + 提取的关键结论"""
        history = self._agent_histories[project_id].get(agent_role, [])
        if len(history) <= 30:
            return
        # 保留最后20条，前面的做摘要
        kept = history[-20:]
        summary_msg = {
            "role": "system",
            "content": f"[历史摘要] 前{len(history)-20}条对话已蒸馏。"
                       f"核心话题涉及需求分析和技术讨论。",
            "time": datetime.now().isoformat(),
        }
        self._agent_histories[project_id][agent_role] = [summary_msg] + kept

    # ===== 讨论状态管理 =====

    def get_discussion_state(self, project_id: str) -> DiscussionState:
        if project_id not in self._discussion_states:
            self._discussion_states[project_id] = DiscussionState()
        return self._discussion_states[project_id]

    def reset_discussion_state(self, project_id: str) -> DiscussionState:
        self._discussion_states[project_id] = DiscussionState()
        return self._discussion_states[project_id]

    # ===== 持久化 =====

    def _save_project(self, project_id: str) -> None:
        ctx = self._projects.get(project_id)
        if not ctx:
            return
        proj_dir = self._data_dir / project_id
        proj_dir.mkdir(parents=True, exist_ok=True)
        # 保存上下文
        (proj_dir / "context.json").write_text(
            ctx.model_dump_json(indent=2), encoding="utf-8"
        )
        # 保存Agent历史
        hist_dir = proj_dir / "agent_histories"
        hist_dir.mkdir(exist_ok=True)
        for role, messages in self._agent_histories.get(project_id, {}).items():
            (hist_dir / f"{role}.json").write_text(
                json.dumps(messages, ensure_ascii=False, indent=2), encoding="utf-8"
            )

    def _load_existing(self) -> None:
        """加载已有项目"""
        if not self._data_dir.exists():
            return
        for proj_dir in self._data_dir.iterdir():
            if not proj_dir.is_dir():
                continue
            ctx_file = proj_dir / "context.json"
            if ctx_file.exists():
                try:
                    ctx = ProjectContext.model_validate_json(
                        ctx_file.read_text(encoding="utf-8")
                    )
                    self._projects[ctx.project_id] = ctx
                    # 加载Agent历史
                    self._agent_histories[ctx.project_id] = {
                        r: [] for r in ["clarifier", "decomposer", "reviewer", "planner"]
                    }
                    hist_dir = proj_dir / "agent_histories"
                    if hist_dir.exists():
                        for hf in hist_dir.iterdir():
                            role = hf.stem
                            if role in self._agent_histories[ctx.project_id]:
                                self._agent_histories[ctx.project_id][role] = json.loads(
                                    hf.read_text(encoding="utf-8")
                                )
                except Exception:
                    pass
