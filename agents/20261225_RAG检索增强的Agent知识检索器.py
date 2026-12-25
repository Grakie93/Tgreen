"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器 (2026-12-25)"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple


@dataclass
class Chunk:
    """知识库中的一个文本片段。"""
    doc_id: str
    text: str
    embedding: List[float]

    def __post_init__(self) -> None:
        if not self.text.strip():
            raise ValueError("chunk 文本不能为空")


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """余弦相似度；维度不一致时返回 0。"""
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class RagRetriever:
    """基于向量召回 + 关键词加权的 RAG 知识检索器。

    支持注册文档片段、按查询召回 Top-K，并可注入一个 LLM 占位函数
    将召回结果拼接为增强上下文后生成答案。
    """

    def __init__(self, embed_fn: Callable[[str], List[float]],
                 llm_fn: Callable[[str], str] | None = None,
                 top_k: int = 3, alpha: float = 0.7) -> None:
        self._embed = embed_fn
        self._llm = llm_fn
        self.top_k = top_k
        self.alpha = alpha
        self._chunks: List[Chunk] = []

    def add_chunks(self, chunks: Sequence[Chunk]) -> None:
        """批量写入知识片段。"""
        self._chunks.extend(chunks)

    def _keyword_score(self, query: str, text: str) -> float:
        """简单词重叠率，作为向量的补充信号。"""
        q = set(query.lower().split())
        t = text.lower().split()
        if not q or not t:
            return 0.0
        return sum(1 for w in t if w in q) / len(t)

    def retrieve(self, query: str, k: int | None = None) -> List[Tuple[float, Chunk]]:
        """返回按综合得分降序排列的 (score, Chunk) 列表。"""
        k = k or self.top_k
        qv = self._embed(query)
        scored: List[Tuple[float, Chunk]] = []
        for c in self._chunks:
            sem = _cosine(qv, c.embedding)
            kw = self._keyword_score(query, c.text)
            scored.append((self.alpha * sem + (1 - self.alpha) * kw, c))
        scored.sort(key=lambda p: p[0], reverse=True)
        return scored[:k]

    def build_context(self, query: str, k: int | None = None) -> str:
        """将召回片段拼接为带编号的上下文文本。"""
        hits = self.retrieve(query, k)
        return "\n".join(f"[{i}] {c.text}" for i, (_, c) in enumerate(hits, 1))

    def answer(self, query: str, k: int | None = None) -> Dict[str, object]:
        """检索 + 生成；未注入 llm_fn 时只返回上下文。"""
        context = self.build_context(query, k)
        prompt = f"问题：{query}\n上下文：\n{context}\n请基于上下文回答。"
        final = self._llm(prompt) if self._llm else ""
        return {"query": query, "context": context, "answer": final}


def _fake_embed(text: str) -> List[float]:
    """占位向量函数：按字符哈希生成定长向量。"""
    vec = [0.0] * 16
    for ch in text.lower():
        vec[ord(ch) % 16] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _fake_llm(prompt: str) -> str:
    """占位 LLM 调用：真实环境替换为模型 API。"""
    return f"[stub-llm] 收到 {len(prompt)} 字符的提示"


if __name__ == "__main__":
    retriever = RagRetriever(embed_fn=_fake_embed, llm_fn=_fake_llm, top_k=2)
    docs = [
        Chunk("d1", "RAG 通过检索外部知识增强模型回答", _fake_embed("RAG 通过检索外部知识增强模型回答")),
        Chunk("d2", "向量数据库用于存储嵌入向量", _fake_embed("向量数据库用于存储嵌入向量")),
        Chunk("d3", "Agent 可以调用工具完成任务", _fake_embed("Agent 可以调用工具完成任务")),
    ]
    retriever.add_chunks(docs)
    result = retriever.answer("RAG 知识检索")
    print("CONTEXT:", result["context"].replace("\n", " | "))
    print("ANSWER:", result["answer"])
