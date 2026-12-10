"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器，日期标记 2026-12-11。

提供一个轻量级的检索器：将文档切块、向量化（占位）并检索 Top-K，
再交给 LLM（占位）做答案生成，供 Agent 调用。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, List, Sequence, Tuple


def _embed(text: str) -> List[float]:
    """占位向量化函数：用词频哈希生成固定维度向量。"""
    dim = 16
    vec = [0.0] * dim
    for ch in text:
        vec[ord(ch) % dim] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _llm(prompt: str) -> str:
    """占位 LLM 调用，真实环境中替换为模型接口。"""
    return f"[LLM 基于上下文回答] {prompt[:60]}..."


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


@dataclass
class Document:
    """文档块及其向量。"""

    doc_id: str
    text: str
    vector: List[float] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.vector:
            self.vector = _embed(self.text)


class RAGRetriever:
    """检索增强知识检索器：索引文档、召回 Top-K、生成答案。"""

    def __init__(self, chunk_size: int = 80, top_k: int = 2,
                 llm: Callable[[str], str] = _llm) -> None:
        """初始化检索器。

        Args:
            chunk_size: 单块最大字符数。
            top_k: 返回的召回片段数量。
            llm: 生成答案的 LLM 调用函数。
        """
        self.chunk_size = chunk_size
        self.top_k = top_k
        self.llm = llm
        self._docs: List[Document] = []

    def add_text(self, text: str, source: str = "doc") -> int:
        """切块并加入索引，返回新增块数。"""
        chunks = [text[i:i + self.chunk_size]
                  for i in range(0, len(text), self.chunk_size)]
        for idx, chunk in enumerate(chunks):
            self._docs.append(Document(f"{source}-{idx}", chunk))
        return len(chunks)

    def retrieve(self, query: str) -> List[Tuple[Document, float]]:
        """向量相似度召回 Top-K 文档块。"""
        qv = _embed(query)
        scored = [(_cosine(qv, d.vector), d) for d in self._docs]
        scored.sort(key=lambda item: item[0], reverse=True)
        return [(doc, score) for score, doc in scored[: self.top_k]]

    def answer(self, query: str) -> str:
        """先检索后生成，返回带来源的答案。"""
        hits = self.retrieve(query)
        context = "\n".join(f"[{d.doc_id}] {d.text}" for d, _ in hits)
        return self.llm(f"问题：{query}\n上下文：\n{context}")

    @property
    def size(self) -> int:
        """索引中的文档块总数。"""
        return len(self._docs)


if __name__ == "__main__":
    retriever = RAGRetriever(chunk_size=40, top_k=2)
    retriever.add_text(
        "RAG 通过检索外部知识增强大模型回答的准确性。"
        "Agent 可以调用检索器获取事实依据，再决定下一步动作。",
        source="kb",
    )
    query = "RAG 如何增强回答？"
    print("索引块数:", retriever.size)
    for doc, score in retriever.retrieve(query):
        print(f"{doc.doc_id} score={score:.3f} text={doc.text}")
    print("答案:", retriever.answer(query))
