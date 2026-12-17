"""
提示词模板缓存哈希键规范化压缩
Auto-generated module skeleton.
"""

"""提示词模板缓存哈希键规范化压缩模块，日期标记 2026-12-17。"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Iterable, Mapping

_WS_RE = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class CacheKey:
    """规范化后的缓存键，包含压缩后的哈希值与原始长度信息。

    Attributes:
        digest: 规范化文本的 SHA-256 十六进制摘要（截断为 16 位）。
        raw_length: 规范化前文本的字符数。
        normalized_length: 规范化后文本的字符数。
    """

    digest: str
    raw_length: int
    normalized_length: int

    def as_str(self) -> str:
        """返回用于缓存索引的紧凑字符串键。"""
        return f"{self.digest}:{self.normalized_length}"


class PromptTemplateKeyBuilder:
    """将提示词模板文本规范化为稳定、可压缩的缓存哈希键。

    规范化步骤：去除首尾空白、折叠连续空白、统一大小写可选项，并可选剔除
    模板变量占位符以提升缓存命中率。所有操作均为纯函数，结果可复现。
    """

    def __init__(
        self,
        *,
        case_insensitive: bool = True,
        strip_variables: bool = False,
        digest_size: int = 16,
    ) -> None:
        """初始化键构建器。

        Args:
            case_insensitive: 是否将文本统一为小写后再哈希。
            strip_variables: 是否移除 ``{{var}}`` 形式的模板变量占位符。
            digest_size: 摘要截断长度（十六进制字符数）。
        """
        if digest_size <= 0:
            raise ValueError("digest_size 必须为正整数")
        self.case_insensitive = case_insensitive
        self.strip_variables = strip_variables
        self.digest_size = digest_size
        self._var_re = re.compile(r"\{\{\s*[A-Za-z_][A-Za-z0-9_]*\s*\}\}")

    def normalize(self, template: str) -> str:
        """对模板文本执行规范化压缩。

        Args:
            template: 原始提示词模板文本。

        Returns:
            规范化并压缩后的文本。
        """
        if not isinstance(template, str):
            raise TypeError("template 必须为 str")
        text = template.strip()
        if self.strip_variables:
            text = self._var_re.sub("", text)
        if self.case_insensitive:
            text = text.lower()
        text = _WS_RE.sub(" ", text)
        return text.strip()

    def build(self, template: str) -> CacheKey:
        """根据原始模板生成缓存键。

        Args:
            template: 原始提示词模板文本。

        Returns:
            包含摘要与长度信息的缓存键对象。
        """
        normalized = self.normalize(template)
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[: self.digest_size]
        return CacheKey(
            digest=digest,
            raw_length=len(template),
            normalized_length=len(normalized),
        )

    def build_many(self, templates: Iterable[str]) -> dict[str, CacheKey]:
        """批量构建缓存键，返回以原始模板为键的映射。

        Args:
            templates: 可迭代的模板文本集合。

        Returns:
            原始模板到缓存键的字典。
        """
        return {tpl: self.build(tpl) for tpl in templates}

    def dedupe(self, templates: Iterable[str]) -> list[str]:
        """基于规范化键对模板列表去重，保留首次出现的原始文本。

        Args:
            templates: 可迭代的模板文本集合。

        Returns:
            去重后的原始模板列表。
        """
        seen: set[str] = set()
        result: list[str] = []
        for tpl in templates:
            key = self.build(tpl)
            if key.as_str() not in seen:
                seen.add(key.as_str())
                result.append(tpl)
        return result


if __name__ == "__main__":
    builder = PromptTemplateKeyBuilder(strip_variables=True)
    raw_templates = [
        "你好，  {{user}}！ 请帮我总结内容。",
        "你好，{{user}}！请帮我总结内容。",
        "Hello   {{name}}, keep it brief.",
    ]
    for raw, key in zip(raw_templates, (builder.build(t) for t in raw_templates)):
        print(f"{raw!r} -> {key.as_str()} (raw={key.raw_length}, norm={key.normalized_length})")
    print("去重结果:", builder.dedupe(raw_templates))
