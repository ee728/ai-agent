"""
ChromaDB 向量存储封装
"""
import json
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from config import CHROMA_PERSIST_PATH, CHROMA_COLLECTIONS


class KnowledgeStore:
    """ChromaDB知识库"""

    def __init__(self, persist_path: str = CHROMA_PERSIST_PATH):
        Path(persist_path).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=persist_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._init_collections()

    def _init_collections(self):
        """初始化所有集合"""
        existing = [c.name for c in self.client.list_collections()]
        for name in CHROMA_COLLECTIONS:
            if name not in existing:
                self.client.create_collection(name=name)

    def get_collection(self, name: str):
        return self.client.get_collection(name=name)

    def ingest(self, collection_name: str, documents: list[dict]) -> int:
        """批量摄入文档"""
        if not documents:
            return 0
        collection = self.get_collection(collection_name)
        ids = [d.get("id", f"doc-{i}") for i, d in enumerate(documents)]
        contents = [d.get("content", "") for d in documents]
        metadatas = [{k: str(v)[:500] for k, v in d.items() if k not in ("id", "content")}
                     for d in documents]

        collection.add(
            ids=ids,
            documents=contents,
            metadatas=metadatas,
        )
        return len(documents)

    def retrieve(self, collection_name: str, query: str, k: int = 5) -> list[dict]:
        """单集合检索"""
        try:
            collection = self.get_collection(collection_name)
            results = collection.query(query_texts=[query], n_results=k)
            docs = []
            if results.get("documents") and results["documents"][0]:
                for i, doc in enumerate(results["documents"][0]):
                    meta = {}
                    if results.get("metadatas") and results["metadatas"][0]:
                        meta = results["metadatas"][0][i] or {}
                    docs.append({"content": doc, **meta})
            return docs
        except Exception:
            return []

    def retrieve_multi(self, collection_names: list[str], query: str,
                        k: int = 5) -> list[dict]:
        """多集合检索"""
        all_docs = []
        for name in collection_names:
            docs = self.retrieve(name, query, k)
            for d in docs:
                d["collection"] = name
            all_docs.extend(docs)
        # 按相关性去重排序（简单按内容长度排序作为代理）
        all_docs.sort(key=lambda x: len(x.get("content", "")), reverse=True)
        return all_docs[:k * 2]

    def load_from_json(self, collection_name: str, json_path: str) -> int:
        """从JSON文件加载知识到指定集合"""
        path = Path(json_path)
        if not path.exists():
            return 0
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            data = [data]
        return self.ingest(collection_name, data)


# 全局单例
_store: Optional[KnowledgeStore] = None


def get_knowledge_store() -> KnowledgeStore:
    global _store
    if _store is None:
        _store = KnowledgeStore()
    return _store
