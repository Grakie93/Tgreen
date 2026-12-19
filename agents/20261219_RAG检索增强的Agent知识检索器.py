"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

"""RAG retrieval-augmented knowledge retriever for agents (2026-12-19)."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Protocol, Sequence, Tuple


class Embedder(Protocol):
    """Interface for turning text into a dense vector."""

    def embed(self, text: str) -> List[float]:
        ...


class HasherEmbedder:
    """Deterministic bag-of-words embedder using hashing (no third-party deps)."""

    def __init__(self, dim: int = 64) -> None:
        self.dim = dim

    def embed(self, text: str) -> List[float]:
        vec = [0.0] * self.dim
        for token in re.findall(r"[a-z0-9\u4e00-\u9fff]+", text.lower()):
            vec[hash(token) % self.dim] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


@dataclass
class Document:
    """A knowledge snippet with optional metadata and a precomputed embedding."""

    doc_id: str
    text: str
    metadata: Dict[str, str] = field(default_factory=dict)
    embedding: List[float] = field(default_factory=list)


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """Cosine similarity for dense vectors of equal length."""
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class RAGKnowledgeRetriever:
    """Dense + lexical hybrid retriever with metadata filtering.

    Usage:
        retriever = RAGKnowledgeRetriever(embedder=HasherEmbedder())
        retriever.add_documents([Document("1", "RAG combines retrieval and generation")])
        hits = retriever.retrieve("retrieval augmented", top_k=3)
    """

    def __init__(self, embedder: Embedder, alpha: float = 0.7) -> None:
        self.embedder = embedder
        self.alpha = alpha  # weight for dense score vs lexical overlap
        self._docs: List[Document] = []

    def add_documents(self, docs: Iterable[Document]) -> None:
        """Index documents, computing embeddings when missing."""
        for doc in docs:
            if not doc.embedding:
                doc.embedding = self.embedder.embed(doc.text)
            self._docs.append(doc)

    @staticmethod
    def _lexical(q: str, text: str) -> float:
        q_tokens = set(re.findall(r"\w+", q.lower()))
        t_tokens = set(re.findall(r"\w+", text.lower()))
        if not q_tokens:
            return 0.0
        return len(q_tokens & t_tokens) / len(q_tokens)

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        where: Callable[[Document], bool] | None = None,
    ) -> List[Tuple[Document, float]]:
        """Return top-k (document, score) pairs ranked by hybrid relevance."""
        q_vec = self.embedder.embed(query)
        scored: List[Tuple[Document, float]] = []
        for doc in self._docs:
            if where and not where(doc):
                continue
            dense = cosine(q_vec, doc.embedding)
            lexical = self._lexical(query, doc.text)
            scored.append((doc, self.alpha * dense + (1 - self.alpha) * lexical))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_k]

    def build_context(self, query: str, top_k: int = 3) -> str:
        """Assemble retrieved snippets into a prompt-ready context string."""
        hits = self.retrieve(query, top_k=top_k)
        return "\n".join(f"[{d.doc_id}] {d.text}" for d, _ in hits)


if __name__ == "__main__":
    retriever = RAGKnowledgeRetriever(embedder=HasherEmbedder(dim=32))
    retriever.add_documents(
        [
            Document("1", "RAG combines retrieval with generation for grounded answers."),
            Document("2", "Agents can use tools to read databases and APIs.", {"type": "tool"}),
            Document("3", "Cosine similarity measures angle between vectors.", {"type": "math"}),
        ]
    )
    for doc, score in retriever.retrieve("how does RAG work", top_k=2):
        print(f"{doc.doc_id}: {score:.3f} -> {doc.text}")
    print("--- context ---")
    print(retriever.build_context("vector similarity", top_k=2))
