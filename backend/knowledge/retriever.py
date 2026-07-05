"""
RAG检索器 - 供Agent在发言前检索相关知识
"""
from typing import Optional

from .store import get_knowledge_store


class KnowledgeRetriever:
    """RAG检索器"""

    def __init__(self):
        self.store = get_knowledge_store()

    def retrieve(
        self,
        collection_names: list[str],
        query: str,
        k: int = 5,
    ) -> list[dict]:
        """检索相关知识"""
        return self.store.retrieve_multi(collection_names, query, k=k)

    def retrieve_for_agent(self, agent_role: str, query: str) -> str:
        """根据Agent角色检索相关知识，返回格式化的上下文字符串"""
        # 不同Agent关注不同的知识类型
        collection_map = {
            "clarifier": ["business_domain", "risk_checklist"],
            "decomposer": ["tech_components", "business_domain", "ac_templates"],
            "reviewer": ["ac_templates", "risk_checklist", "business_domain"],
            "planner": ["ac_templates", "risk_checklist", "tech_components"],
        }
        collections = collection_map.get(agent_role,
            ["business_domain", "tech_components"])

        results = self.retrieve(collections, query, k=k)
        if not results:
            return ""

        parts = ["\n【知识库参考】\n"]
        for r in results:
            content = r.get("content", "")[:300]
            col = r.get("collection", "")
            parts.append(f"- [{col}] {content}")

        return "\n".join(parts)


# 全局单例
_retriever: Optional[KnowledgeRetriever] = None


def get_retriever() -> KnowledgeRetriever:
    global _retriever
    if _retriever is None:
        _retriever = KnowledgeRetriever()
    return _retriever
