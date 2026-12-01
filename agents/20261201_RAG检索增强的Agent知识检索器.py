"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器。

模块提供一个轻量的检索增强生成（RAG）检索器：把文档切块、建立
关键词/词频倒排索引，按查询相似度召回片段，并拼装成供 LLM 使用的
上下文。日期标记：2026-12-01。
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple


def _tokenize(text: str) -> List[str]:
    """将文本切分为小写词元，兼容中英文（中文按单字）。"""
    return re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text.lower())


def placeholder_llm(prompt: str) -> str:
    """占位 LLM 调用，实际项目中替换为真实接口。"""
    return f"[LLM 占位输出] 已收到 {len(prompt)} 字符的上下文。"


@dataclass
class Chunk:
    """一个文档片段及其统计信息。"""

    chunk_id: int
    text: str
    tokens: List[str] = field(default_factory=list)


class RagRetriever:
    """基于词频倒排索引的 RAG 知识检索器。

    用法::

        r = RagRetriever()
        r.add_documents(["文档一正文", "文档二正文"])
        ctx = r.build_context("查询内容", top_k=2)
    """

    def __init__(self, chunk_size: int = 120, llm: Callable[[str], str] = placeholder_llm) -> None:
        self.chunk_size = chunk_size
        self.llm = llm
        self.chunks: List[Chunk] = []
        self.inverted: Dict[str, List[int]] = {}
        self._idf: Dict[str, float] = {}

    def _split(self, text: str) -> List[str]:
        """按固定长度切块，尽量在空白处断开。"""
        pieces: List[str] = []
        for para in text.split("\n"):
            para = para.strip()
            while para:
                if len(para) <= self.chunk_size:
                    pieces.append(para)
                    break
                cut = para.rfind(" ", 0, self.chunk_size)
                cut = cut if cut > 0 else self.chunk_size
                pieces.append(para[:cut].strip())
                para = para[cut:].strip()
        return [p for p in pieces if p]

    def add_documents(self, docs: Sequence[str]) -> int:
        """批量加入文档，返回新增片段数并重建 IDF。"""
        added = 0
        for doc in docs:
            for piece in self._split(doc):
                cid = len(self.chunks)
                toks = _tokenize(piece)
                self.chunks.append(Chunk(cid, piece, toks))
                for tok in set(toks):
                    self.inverted.setdefault(tok, []).append(cid)
                added += 1
        self._rebuild_idf()
        return added

    def _rebuild_idf(self) -> None:
        """重建逆文档频率。"""
        n = max(len(self.chunks), 1)
        self._idf = {
            tok: math.log((n + 1) / (len(ids) + 1)) + 1.0
            for tok, ids in self.inverted.items()
        }

    def _score(self, query_tokens: Sequence[str], cid: int) -> float:
        """TF-IDF 余弦相似度打分。"""
        chunk = self.chunks[cid]
        if not chunk.tokens:
            return 0.0
        tf: Dict[str, int] = {}
        for tok in chunk.tokens:
            tf[tok] = tf.get(tok, 0) + 1
        score, norm_q, norm_d = 0.0, 0.0, 0.0
        for q in set(query_tokens):
            w = self._idf.get(q, 0.0) * (1.0 + math.log(tf.get(q, 0)))
            score += w
            norm_q += self._idf.get(q, 0.0) ** 2
        norm_d = sum((self._idf.get(t, 0.0) * (1.0 + math.log(c))) ** 2 for t, c in tf.items())
        if norm_q <= 0 or norm_d <= 0:
            return 0.0
        return score / (math.sqrt(norm_q) * math.sqrt(norm_d))

    def retrieve(self, query: str, top_k: int = 3) -> List[Tuple[Chunk, float]]:
        """召回与查询最相关的片段，返回 (片段, 得分) 列表。"""
        q_tokens = _tokenize(query)
        candidates = set()
        for tok in set(q_tokens):
            candidates.update(self.inverted.get(tok, []))
        scored = [(self.chunks[cid], self._score(q_tokens, cid)) for cid in candidates]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def build_context(self, query: str, top_k: int = 3) -> str:
        """召回片段并拼装为 LLM 可用的上下文。"""
        hits = self.retrieve(query, top_k)
        if not hits:
            return "（无相关知识）"
        parts = [f"[片段{i + 1}|score={s:.3f}] {c.text}" for i, (c, s) in enumerate(hits)]
        return "\n".join(parts)

    def answer(self, query: str, top_k: int = 3) -> str:
        """检索增强生成：拼接上下文后调用 LLM。"""
        context = self.build_context(query, top_k)
        return self.llm(f"问题：{query}\n上下文：\n{context}\n请基于上下文回答。")


if __name__ == "__main__":
    retriever = RagRetriever(chunk_size=40)
    docs = [
        "RAG 通过检索外部知识提升大模型回答的准确性，减少幻觉。\n检索器负责召回相关片段，生成器负责组织答案。",
        "Agent 是一个能感知环境并采取行动的系统，常由规划、记忆和工具调用构成。\n工具调用让 Agent 能访问外部 API。",
        "向量检索与关键词检索各有优势，混合检索常能获得更稳定的召回效果。",
    ]
    print("新增片段:", retriever.add_documents(docs))
    print("上下文:\n" + retriever.build_context("RAG 检索如何减少幻觉", top_k=2))
    print("回答:\n" + retriever.answer("Agent 的工具调用是什么", top_k=2))
