"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

# RAG 检索增强的 Agent 知识检索器 | 2026-12-24
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple


@dataclass
class Document:
    """知识库中的一条文档及其向量表示。"""
    doc_id: str
    text: str
    embedding: List[float] = field(default_factory=list)


def default_embed(text: str, dim: int = 32) -> List[float]:
    """占位向量化函数：按字符哈希累加到固定维度并做 L2 归一化。"""
    vec = [0.0] * dim
    for ch in re.findall(r"\w", text.lower()):
        vec[hash(ch) % dim] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """计算两个向量的余弦相似度。"""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class RagRetriever:
    """RAG 检索增强的 Agent 知识检索器。

    负责文档入库（向量化）、相似度召回与上下文拼装，
    供 Agent 在调用 LLM 前获取外部知识。
    """

    def __init__(
        self,
        embed: Callable[[str], List[float]] = default_embed,
        top_k: int = 3,
        token_budget: int = 800,
    ) -> None:
        self.embed = embed
        self.top_k = top_k
        self.token_budget = token_budget
        self._docs: List[Document] = []

    def add_documents(self, texts: Sequence[str]) -> int:
        """批量入库文本，返回新增文档数量。"""
        for i, text in enumerate(texts):
            self._docs.append(
                Document(f"doc-{len(self._docs) + i}", text, self.embed(text))
            )
        return len(texts)

    def search(self, query: str, top_k: Optional[int] = None) -> List[Tuple[Document, float]]:
        """按余弦相似度召回最相关的文档及分数。"""
        if not self._docs:
            return []
        q_vec = self.embed(query)
        scored = [(d, cosine(q_vec, d.embedding)) for d in self._docs]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[: top_k or self.top_k]

    def build_context(self, query: str) -> str:
        """召回文档并拼接为受 token 预算限制的上下文。"""
        chunks: List[str] = []
        used = 0
        for doc, _ in self.search(query):
            cost = len(doc.text)
            if used + cost > self.token_budget:
                break
            chunks.append(f"[{doc.doc_id}] {doc.text}")
            used += cost
        return "\n".join(chunks)

    def answer(self, query: str) -> str:
        """占位 LLM 调用：将检索上下文拼接进提示词并返回模拟答案。"""
        context = self.build_context(query)
        return f"基于知识库检索结果回答「{query}」：\n{context}"


if __name__ == "__main__":
    retriever = RagRetriever(top_k=2, token_budget=300)
    retriever.add_documents([
        "RAG 通过向量检索为大模型注入外部知识。",
        "Agent 可以根据工具返回结果决定下一步动作。",
        "向量相似度常用余弦距离衡量。",
    ])
    print(retriever.answer("RAG 如何为大模型注入知识？"))
