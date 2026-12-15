"""
RAG 检索增强的 Agent 知识检索器
Auto-generated module skeleton.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple

__date__ = "2026-12-15"


@dataclass
class Document:
    """单个知识片段。"""
    doc_id: str
    text: str
    metadata: Dict[str, str] = field(default_factory=dict)


def _default_embed(text: str) -> List[float]:
    """占位向量化函数：真实环境替换为 LLM/Embedding 接口。"""
    return [float(len(text)), float(sum(map(ord, text)) % 997)]


class Retriever:
    """RAG 检索增强的 Agent 知识检索器。

    负责对文档做向量化、按查询做相似度召回，并可选地调用 LLM
    对召回结果进行增强重排或摘要。
    """

    def __init__(
        self,
        documents: Sequence[Document] | None = None,
        embed: Callable[[str], List[float]] = _default_embed,
        llm: Callable[[str], str] | None = None,
    ) -> None:
        self._embed = embed
        self._llm = llm
        self._docs: List[Document] = []
        self._vectors: List[List[float]] = []
        for doc in documents or ():
            self.add(doc)

    @staticmethod
    def _cosine(a: List[float], b: List[float]) -> float:
        """余弦相似度（含零向量保护）。"""
        dot = sum(x * y for x, y in zip(a, b))
        na = sum(x * x for x in a) ** 0.5
        nb = sum(y * y for y in b) ** 0.5
        return dot / (na * nb) if na and nb else 0.0

    def add(self, doc: Document) -> None:
        """加入一篇文档并预先计算向量。"""
        self._docs.append(doc)
        self._vectors.append(self._embed(doc.text))

    def retrieve(self, query: str, top_k: int = 3) -> List[Tuple[Document, float]]:
        """按余弦相似度召回 top_k 篇文档。"""
        qv = self._embed(query)
        scored = [(d, self._cosine(qv, v)) for d, v in zip(self._docs, self._vectors)]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:top_k]

    def answer(self, query: str, top_k: int = 3) -> str:
        """检索并拼接上下文；若提供 LLM 则交给其生成答案。"""
        hits = self.retrieve(query, top_k)
        context = "\n".join(f"[{i + 1}] {d.text}" for i, (d, _) in enumerate(hits))
        if self._llm is not None:
            return self._llm(f"问题：{query}\n资料：\n{context}\n请作答。")
        return context or "未检索到相关内容。"


if __name__ == "__main__":
    cor = [
        Document("d1", "RAG 通过检索外部知识降低幻觉。"),
        Document("d2", "Agent 可调用工具规划任务步骤。"),
        Document("d3", "向量数据库用于高效相似度搜索。"),
    ]
    retriever = Retriever(cor, llm=lambda p: f"[LLM 占位输出]\n{p[:40]}")
    for doc, score in retriever.retrieve("向量检索如何减少幻觉", top_k=2):
        print(f"{doc.doc_id} {score:.3f} :: {doc.text}")
    print(retriever.answer("代理如何规划任务", top_k=2))
