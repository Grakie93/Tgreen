"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器 (2026-12-25)。"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple


@dataclass
class Chunk:
    """知识片段。"""
    chunk_id: str
    text: str
    vector: List[float] = field(default_factory=list)


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """余弦相似度，零向量返回 0。"""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return 0.0 if na == 0 or nb == 0 else dot / (na * nb)


class RAGRetriever:
    """基于向量检索的 RAG 知识检索器，支持 top-k 召回与上下文拼接。

    Args:
        embed: 文本 -> 向量 的嵌入函数。
        top_k: 默认召回条数。
        min_score: 低于该相似度的片段被过滤。
    """

    def __init__(
        self,
        embed: Callable[[str], List[float]],
        top_k: int = 3,
        min_score: float = 0.2,
    ) -> None:
        self._embed = embed
        self.top_k = top_k
        self.min_score = min_score
        self._store: Dict[str, Chunk] = {}

    def add_document(self, doc_id: str, text: str, chunk_size: int = 120) -> int:
        """按固定长度切分文档并入库，返回新增片段数。"""
        added = 0
        for i in range(0, len(text), chunk_size):
            seg = text[i: i + chunk_size].strip()
            if not seg:
                continue
            cid = f"{doc_id}#{i // chunk_size}"
            self._store[cid] = Chunk(cid, seg, self._embed(seg))
            added += 1
        return added

    def search(self, query: str, top_k: int | None = None) -> List[Tuple[Chunk, float]]:
        """按相似度降序返回 top-k 片段及分数。"""
        k = top_k or self.top_k
        qv = self._embed(query)
        scored = [
            (c, _cosine(qv, c.vector))
            for c in self._store.values()
            if c.vector
        ]
        scored = [item for item in scored if item[1] >= self.min_score]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:k]

    def build_context(self, query: str, top_k: int | None = None) -> str:
        """检索并拼装为可注入 LLM 的上下文文本。"""
        hits = self.search(query, top_k)
        if not hits:
            return ""
        return "\n---\n".join(f"[{c.chunk_id}] {c.text}" for c, _ in hits)

    def answer(self, query: str, llm: Callable[[str], str]) -> str:
        """RAG 主流程：检索 -> 构造 prompt -> 调用占位 LLM。"""
        ctx = self.build_context(query)
        prompt = (
            f"请基于以下资料回答问题，若无相关信息请说明。\n资料：\n{ctx}\n问题：{query}"
        )
        return llm(prompt)


def _fake_embed(text: str) -> List[float]:
    """占位嵌入函数：按字符哈希生成 8 维向量。"""
    vec = [0.0] * 8
    for ch in text:
        vec[ord(ch) % 8] += 1.0
    return vec


def _placeholder_llm(prompt: str) -> str:
    """占位 LLM 调用。"""
    return f"[LLM] prompt_len={len(prompt)}"


if __name__ == "__main__":
    rag = RAGRetriever(_fake_embed, top_k=2)
    rag.add_document("rag", "RAG 通过检索外部知识增强生成质量。检索阶段召回相关片段，生成阶段拼接上下文。")
    rag.add_document("agent", "Agent 可以调用工具并规划多步任务，检索器是其常见组件之一。")
    for chunk, score in rag.search("检索增强生成"):
        print(f"{chunk.chunk_id}  score={score:.3f}  {chunk.text[:40]}...")
    print(rag.answer("什么是 RAG？", _placeholder_llm))
