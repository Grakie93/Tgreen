"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG 检索增强的 Agent 知识检索器（2026-12-17）。"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence


@dataclass(frozen=True)
class Document:
    """知识库文档单元。"""
    doc_id: str
    text: str
    tags: tuple[str, ...] = ()


def _tokenize(text: str) -> list[str]:
    """极简分词：按空白切分并转小写。"""
    return [tok for tok in text.lower().split() if tok]


def _embed(text: str) -> list[float]:
    """占位向量化接口，真实环境应替换为嵌入模型调用。"""
    return [float(len(tok)) for tok in _tokenize(text)]


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """余弦相似度，长度不一致时按较短者对齐。"""
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    dot = sum(a[i] * b[i] for i in range(n))
    na = math.sqrt(sum(x * x for x in a[:n]))
    nb = math.sqrt(sum(x * x for x in b[:n]))
    return dot / (na * nb) if na and nb else 0.0


@dataclass
class RAGRetriever:
    """RAG 检索器：向量召回 + 关键词重排，为 Agent 提供带上下文的知识片段。"""
    documents: list[Document] = field(default_factory=list)
    embed_fn: Callable[[str], list[float]] = _embed
    _vectors: dict[str, list[float]] = field(default_factory=dict, init=False)

    def add_documents(self, docs: Iterable[Document]) -> None:
        """批量写入文档并缓存其向量。"""
        for doc in docs:
            self.documents.append(doc)
            self._vectors[doc.doc_id] = self.embed_fn(doc.text)

    def _score(self, query: str, doc: Document) -> float:
        """综合向量相似度与关键词覆盖率打分。"""
        q_vec = self.embed_fn(query)
        vec_score = _cosine(q_vec, self._vectors.get(doc.doc_id, []))
        q_tokens = set(_tokenize(query))
        d_tokens = set(_tokenize(doc.text))
        kw_score = len(q_tokens & d_tokens) / len(q_tokens) if q_tokens else 0.0
        return 0.7 * vec_score + 0.3 * kw_score

    def retrieve(self, query: str, top_k: int = 3, min_score: float = 0.0) -> list[Document]:
        """返回得分最高的 top_k 篇文档。"""
        scored = [(self._score(query, d), d) for d in self.documents]
        scored = [item for item in scored if item[0] >= min_score]
        scored.sort(key=lambda item: item[0], reverse=True)
        return [doc for _, doc in scored[:top_k]]

    def build_context(self, query: str, top_k: int = 3) -> str:
        """将召回结果拼接为可直接注入提示词的上下文文本。"""
        hits = self.retrieve(query, top_k=top_k)
        if not hits:
            return "（未检索到相关知识）"
        return "\n".join(f"[{i}] {d.text}" for i, d in enumerate(hits, 1))


def answer(prompt: str, context: str) -> str:
    """占位 LLM 调用：真实实现应把 context 注入系统提示词后请求模型。"""
    return f"基于上下文作答：{context[:60]}... | 问题：{prompt}"


if __name__ == "__main__":
    retriever = RAGRetriever()
    retriever.add_documents([
        Document("1", "Agent 通过工具调用访问外部 API 获取实时数据", ("tool",)),
        Document("2", "RAG 检索增强生成结合向量召回与关键词重排提升准确率", ("rag",)),
        Document("3", "知识库需要定期更新以保证检索内容的新鲜度", ("kb",)),
    ])
    q = "RAG 如何提升检索准确率"
    print(retriever.build_context(q, top_k=2))
    print(answer(q, retriever.build_context(q, top_k=2)))
