"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器（2026-12-08）。

提供文档切分、向量化占位、Top-K 检索与答案生成的极简实现，
供 Agent 在推理前补充外部知识使用。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple


def embed(text: str) -> List[float]:
    """向量化占位函数：按字符哈希生成固定维度伪向量。"""
    dim = 32
    vec = [0.0] * dim
    for ch in text:
        vec[hash(ch) % dim] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def llm_answer(prompt: str) -> str:
    """LLM 调用占位函数：真实场景替换为模型接口。"""
    return f"[LLM] 基于检索上下文生成的回答（{len(prompt)} 字符输入）"


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """计算两个向量的余弦相似度。"""
    return sum(x * y for x, y in zip(a, b))


@dataclass
class Chunk:
    """文档切分后的知识片段。"""

    doc_id: str
    text: str
    vector: List[float] = field(init=False)

    def __post_init__(self) -> None:
        self.vector = embed(self.text)


class RAGRetriever:
    """RAG 知识检索器：索引文档、按查询召回 Top-K 片段并增强生成。"""

    def __init__(self, chunk_size: int = 120, top_k: int = 3) -> None:
        self.chunk_size = chunk_size
        self.top_k = top_k
        self._chunks: List[Chunk] = []

    def _split(self, text: str) -> List[str]:
        """按固定长度切分文本，忽略空白片段。"""
        return [text[i : i + self.chunk_size].strip()
                for i in range(0, len(text), self.chunk_size)
                if text[i : i + self.chunk_size].strip()]

    def add_document(self, doc_id: str, text: str) -> int:
        """将文档切分并加入索引，返回新增片段数。"""
        parts = self._split(text)
        self._chunks.extend(Chunk(doc_id, p) for p in parts)
        return len(parts)

    def retrieve(self, query: str, top_k: int | None = None) -> List[Tuple[float, Chunk]]:
        """检索与查询最相似的 Top-K 片段，返回 (分数, 片段) 列表。"""
        if not self._chunks:
            return []
        qv = embed(query)
        scored = [(cosine(qv, c.vector), c) for c in self._chunks]
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[: top_k or self.top_k]

    def answer(self, query: str, generator: Callable[[str], str] = llm_answer) -> str:
        """检索上下文并拼装提示，调用生成器返回增强回答。"""
        hits = self.retrieve(query)
        context = "\n".join(f"[{c.doc_id}] {c.text}" for _, c in hits)
        prompt = f"问题：{query}\n上下文：\n{context}\n请作答："
        return generator(prompt)


if __name__ == "__main__":
    rag = RAGRetriever(chunk_size=60, top_k=2)
    rag.add_document("doc1", "RAG 通过检索外部知识增强大模型回答的准确性。检索器负责找到相关片段。")
    rag.add_document("doc2", "Agent 在推理前可调用检索器补充上下文，降低幻觉风险。")
    for score, chunk in rag.retrieve("如何降低幻觉风险"):
        print(f"{score:.3f}  {chunk.doc_id}: {chunk.text[:30]}...")
    print(rag.answer("RAG 的作用是什么？"))
