"""Tokenizer adapters and token-safe representation splitting."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Protocol


class TokenCounter(Protocol):
    revision: str

    def count(self, text: str, *, add_special_tokens: bool = True) -> int:
        ...


@dataclass(frozen=True)
class WhitespaceTokenCounter:
    """Deterministic offline fallback, useful only for tests and dry runs."""

    special_tokens: int = 0
    revision: str = "whitespace-v1"

    def count(self, text: str, *, add_special_tokens: bool = True) -> int:
        count = len(text.split())
        return count + (self.special_tokens if add_special_tokens else 0)


class TokenizerTokenCounter:
    """Adapter for a Hugging Face/tiktoken-like tokenizer.

    The adapter always asks the tokenizer to add special tokens.  This is
    important because the 512-token decision is about the actual embedding
    input, not a word-count approximation.
    """

    def __init__(self, tokenizer: Any, *, revision: str = "unknown") -> None:
        self.tokenizer = tokenizer
        self.revision = revision

    def count(self, text: str, *, add_special_tokens: bool = True) -> int:
        encoded = self.tokenizer.encode(text, add_special_tokens=add_special_tokens)
        return len(encoded)


class TiktokenTokenCounter:
    """Tokenizer counter for OpenAI embedding models."""

    def __init__(self, model_name: str, *, revision: str | None = None) -> None:
        try:
            import tiktoken
        except ImportError as exc:
            raise RuntimeError("tiktoken is required for an OpenAI embedding tokenizer") from exc
        try:
            encoding = tiktoken.encoding_for_model(model_name)
        except KeyError as exc:
            raise ValueError(
                f"tiktoken has no registered encoding for {model_name!r}; explicitly configure a supported embedding tokenizer"
            ) from exc
        self.encoding = encoding
        self.revision = revision or f"tiktoken:{model_name}"

    def count(self, text: str, *, add_special_tokens: bool = True) -> int:
        # Embedding endpoints use the encoding directly; there are no chat
        # special tokens to add to this input.  The flag is accepted to keep
        # the TokenCounter protocol uniform.
        return len(self.encoding.encode(text))


def _sentences(text: str) -> list[str]:
    parts = [part.strip() for part in re.split(r"(?<=[.!?;。！？])\s+|\n+", text) if part.strip()]
    return parts or [text.strip()]


def _pack_words(text: str, *, fits: Any) -> list[str]:
    words = text.split()
    if not words:
        return []
    pieces: list[str] = []
    current: list[str] = []
    for word in words:
        candidate = " ".join(current + [word])
        if current and not fits(candidate):
            pieces.append(" ".join(current))
            current = [word]
        else:
            current.append(word)
    if current:
        pieces.append(" ".join(current))
    if any(not fits(piece) for piece in pieces):
        raise ValueError("one extraction token cannot fit the embedding budget; truncation is forbidden")
    return pieces


def split_text_with_context(
    text: str,
    context: str,
    *,
    prefix: str,
    counter: TokenCounter,
    max_tokens: int,
) -> list[str]:
    """Pack complete sentences, then words, without dropping source text.

    Context and the embedding prefix are included in every fit check.  The
    function returns the original text as one item when it fits, including the
    exact boundary case.  A token that cannot fit is an explicit error instead
    of being silently truncated.
    """
    if max_tokens <= 0:
        raise ValueError("max_tokens must be positive")

    def candidate(value: str) -> str:
        return "".join((prefix, context, "\n" if context else "", value))

    def fits(value: str) -> bool:
        return counter.count(candidate(value), add_special_tokens=True) <= max_tokens

    if fits(text):
        return [text]

    pieces: list[str] = []
    current = ""
    for sentence in _sentences(text):
        merged = f"{current} {sentence}".strip() if current else sentence
        if current and not fits(merged):
            pieces.append(current)
            current = sentence
        else:
            current = merged
    if current:
        pieces.append(current)

    expanded: list[str] = []
    for piece in pieces:
        if fits(piece):
            expanded.append(piece)
        else:
            expanded.extend(_pack_words(piece, fits=fits))
    if " ".join(expanded).split() != text.split():
        raise ValueError("extraction splitter did not preserve all source facts/tokens")
    return expanded
