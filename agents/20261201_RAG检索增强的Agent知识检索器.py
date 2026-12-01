"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""RAG 检索增强的 Agent 知识检索器（2026-12-01）。

提供基于向量相似度与关键词加权的简易检索器，并封装 LLM 调用占位接口。
仅依赖标准库，可直接导入或运行演示。
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple


def _tokenize(text: str) -> List[str]:
    """简易分词：小写化后按非字母数字切分，保留中文单字。"""
    return [t for t in re.split(r"[\s,，。.;；:：!！?？()（）\[\]\"']+", text.lower()) if t]


def _cosine(a: Dict[str, float], b: Dict[str, float]) -> float:
    """计算两个稀疏向量的余弦相似度。"""
    if not a or not b:
        return 0.0
    dot = sum(v * b[k] for k, v in a.items() if k in b)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def embed(text: str) -> Dict[str, float]:
    """占位嵌入函数：以词频构造稀疏向量（真实场景替换为模型调用）。"""
    vec: Dict[str, float] = {}
    for tok in _tokenize(text):
        vec[tok] = vec.get(tok, 0.0) + 1.0
    return vec


def llm_complete(prompt: str) -> str:
    """占位 LLM 调用：返回拼接的提示摘要（真实场景替换为 API 调用）。"""
    return "[LLM] " + prompt.strip()[:200]


@dataclass
class Document:
    """知识库文档单元。"""

    doc_id: str
    text: str
    metadata: Dict[str, str] = field(default_factory=dict)


@dataclass
class Retrieved:
    """一次检索命中的结果。"""

    doc: Document
    score: float


class RAGKnowledgeRetriever:
    """RAG 检索增强知识检索器。

    结合稀疏向量相似度与关键词重叠度对文档打分，支持过滤与 top-k 检索，
    并可基于检索上下文构造增强提示交由 LLM 生成回答。
    """

    def __init__(self, retriever_llm: Optional[Callable[[str], str]] = None) -> None:
        self._docs: Dict[str, Document] = {}
        self._vectors: Dict[str, Dict[str, float]] = {}
        self._llm = retriever_llm or llm_complete

    def add_documents(self, docs: Iterable[Document]) -> None:
        """批量加入文档并预计算向量。"""
        for doc in docs:
            self._docs[doc.doc_id] = doc
            self._vectors[doc.doc_id] = embed(doc.text)

    def _keyword_score(self, query_tokens: Sequence[str], doc: Document) -> float:
        """关键词覆盖率打分，权重低于向量分数。"""
        if not query_tokens:
            return 0.0
        doc_tokens = set(_tokenize(doc.text))
        hits = sum(1 for t in query_tokens if t in doc_tokens)
        return hits / len(query_tokens)

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        filters: Optional[Dict[str, str]] = None,
    ) -> List[Retrieved]:
        """检索与查询最相关的文档，支持元数据过滤。"""
        q_vec = embed(query)
        q_tokens = _tokenize(query)
        results: List[Retrieved] = []
        for doc_id, doc in self._docs.items():
            if filters and any(doc.metadata.get(k) != v for k, v in filters.items()):
                continue
            score = 0.7 * _cosine(q_vec, self._vectors[doc_id]) + 0.3 * self._keyword_score(q_tokens, doc)
            if score > 0:
                results.append(Retrieved(doc, score))
        results.sort(key=lambda r: r.score, reverse=True)
        return results[: max(0, top_k)]

    def answer(self, query: str, top_k: int = 3) -> str:
        """检索上下文并构造增强提示，调用 LLM 生成回答。"""
        hits = self.retrieve(query, top_k=top_k)
        context = "\n".join(f"[{h.doc.doc_id}] {h.doc.text}" for h in hits) or "（无相关文档）"
        prompt = f"基于以下资料回答问题：\n{context}\n\n问题：{query}"
        return self._llm(prompt)


if __name__ == "__main__":
    corpus = [
        Document("d1", "RAG 通过向量检索增强大模型的事实准确性。", {"topic": "rag"}),
        Document("d2", "Agent 可以自主规划并使用工具完成任务。", {"topic": "agent"}),
        Document("d3", "知识库需要定期更新以保持检索质量。", {"topic": "rag"}),
    ]
    retriever = RAGKnowledgeRetriever()
    retriever.add_documents(corpus)
    print("检索结果：")
    for item in retriever.retrieve("RAG 检索增强", top_k=2):
        print(f"  {item.doc.doc_id} score={item.score:.3f}")
    print("增强回答：", retriever.answer("什么是 RAG？", top_k=1))
