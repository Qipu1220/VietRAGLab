"""Local Sentence Transformers embedding backend."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from types import MethodType
from typing import Optional, Sequence

import numpy as np


def _cpu_sdpa_forward(self, qkv, causal=None, key_padding_mask=None):
    """Use the equivalent fp32 SDPA kernel for pinned Jina eval attention."""
    import torch
    from torch.nn import functional as functional

    effective_causal = self.causal if causal is None else causal
    if self.training or effective_causal or qkv.device.type != "cpu" or qkv.dtype != torch.float32:
        return self._vietraglab_original_forward(qkv, causal=causal, key_padding_mask=key_padding_mask)
    q, k, v = (item.transpose(1, 2) for item in qkv.unbind(dim=2))
    mask = None
    if key_padding_mask is not None:
        mask = torch.full((qkv.shape[0], 1, 1, qkv.shape[1]), -10000.0,
                          dtype=qkv.dtype, device=qkv.device)
        mask.masked_fill_(key_padding_mask[:, None, None, :], 0.0)
    result = functional.scaled_dot_product_attention(
        q, k, v, attn_mask=mask, dropout_p=0.0,
        scale=self.softmax_scale or q.shape[-1] ** -0.5,
    )
    return result.transpose(1, 2)


def _enable_jina_cpu_sdpa(model, code_revision: str) -> int:
    replaced = 0
    for module in model.modules():
        if module.__class__.__name__ != "SelfAttention":
            continue
        if code_revision not in module.__class__.__module__:
            raise RuntimeError("CPU SDPA adapter requires the pinned Jina attention implementation")
        module._vietraglab_original_forward = module.forward
        module.forward = MethodType(_cpu_sdpa_forward, module)
        replaced += 1
    if not replaced:
        raise RuntimeError("CPU SDPA adapter found no supported Jina SelfAttention layers")
    return replaced


def _hydrate_pinned_remote_code(repository: str, revision: str) -> None:
    """Materialize every pinned Python dependency in Transformers' module cache.

    Transformers can leave an external ``auto_map`` repository half-populated:
    once a parent module exists it does not revisit that parent's relative
    imports, so a prior interrupted load later fails on files such as ``mha.py``.
    Hydrating the complete pinned Python snapshot makes retries deterministic.
    """
    try:
        from huggingface_hub import snapshot_download
        from transformers.dynamic_module_utils import (
            HF_MODULES_CACHE,
            TRANSFORMERS_DYNAMIC_MODULE_NAME,
            create_dynamic_module,
        )
    except ImportError as exc:
        raise RuntimeError("Pinned remote embedding code requires huggingface-hub and transformers") from exc

    snapshot = Path(snapshot_download(
        repo_id=repository,
        revision=revision,
        allow_patterns=["*.py", "**/*.py"],
    ))
    if snapshot.name != revision:
        raise RuntimeError(
            f"remote code snapshot resolved to {snapshot.name}, expected pinned revision {revision}"
        )
    relative_destination = Path(TRANSFORMERS_DYNAMIC_MODULE_NAME) / Path(repository) / revision
    create_dynamic_module(relative_destination)
    destination = Path(HF_MODULES_CACHE) / relative_destination
    for source in snapshot.rglob("*.py"):
        target = destination / source.relative_to(snapshot)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".{target.name}.{os.getpid()}.tmp")
        try:
            shutil.copyfile(source, temporary)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)


def encode_e5(
    texts: Sequence[str],
    *,
    model_name: str,
    batch_size: int,
    device: Optional[str],
    dimension: Optional[int],
    revision: Optional[str] = None,
    code_revision: Optional[str] = None,
    code_repository: Optional[str] = None,
    trust_remote_code: bool = False,
    task: Optional[str] = None,
    prompt_name: Optional[str] = None,
    max_length: Optional[int] = None,
    long_input_strategy: str = "error",
    cpu_attention_backend: Optional[str] = None,
    resident_model=None,
    show_progress_bar: bool = True,
) -> tuple[np.ndarray, dict[str, object]]:
    """Encode text without allowing Sentence Transformers to truncate silently."""
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError("Sentence Transformers embeddings require: uv sync --extra dense") from exc
    if long_input_strategy not in {"error", "right_truncate"}:
        raise ValueError("long input strategy must be error or right_truncate")
    if resident_model is None and trust_remote_code and code_repository and code_revision:
        _hydrate_pinned_remote_code(code_repository, code_revision)
    model = resident_model if resident_model is not None else SentenceTransformer(
        model_name, device=device, revision=revision,
        trust_remote_code=trust_remote_code,
    )
    if cpu_attention_backend is not None and resident_model is None:
        if cpu_attention_backend != "torch-sdpa-v1" or model_name != "jinaai/jina-embeddings-v3" or not code_revision:
            raise ValueError("CPU attention backend is supported only for pinned Jina v3")
        _enable_jina_cpu_sdpa(model, code_revision)
    if code_revision:
        try:
            runtime_module = model[0].auto_model.__class__.__module__
        except (AttributeError, IndexError, TypeError):
            runtime_module = ""
        if code_revision not in runtime_module:
            repository = f" from {code_repository}" if code_repository else ""
            raise RuntimeError(
                f"loaded remote code{repository} does not match pinned revision {code_revision}"
            )
    runtime_limit = int(getattr(model, "max_seq_length", 0) or 0)
    chosen_limit = max_length or runtime_limit
    if chosen_limit and runtime_limit and chosen_limit > runtime_limit:
        raise ValueError(
            f"configured max length {chosen_limit} exceeds runtime model limit {runtime_limit}"
        )
    if chosen_limit:
        model.max_seq_length = chosen_limit
    prompt = ""
    prompts = getattr(model, "prompts", {}) or {}
    if prompt_name:
        if prompt_name not in prompts:
            raise ValueError(f"model has no prompt named {prompt_name!r}")
        prompt = str(prompts[prompt_name])
    prepared = list(texts)
    lengths = [len(model.tokenizer(prompt + text, add_special_tokens=True)["input_ids"])
               for text in prepared]
    oversized = [index for index, length in enumerate(lengths) if chosen_limit and length > chosen_limit]
    if oversized and long_input_strategy == "error":
        position = oversized[0]
        raise ValueError(
            f"embedding input at position {position} has {lengths[position]} tokens, "
            f"exceeding configured limit {chosen_limit}; input was not truncated"
        )
    if oversized:
        prompt_tokens = len(model.tokenizer(prompt, add_special_tokens=False)["input_ids"])
        content_limit = chosen_limit - prompt_tokens - 2
        if content_limit <= 0:
            raise ValueError("embedding prompt leaves no room for input tokens")
        for position in oversized:
            token_ids = model.tokenizer(
                prepared[position], add_special_tokens=False, truncation=True,
                max_length=content_limit,
            )["input_ids"]
            while token_ids:
                shortened = model.tokenizer.decode(token_ids, skip_special_tokens=True)
                actual = len(model.tokenizer(prompt + shortened, add_special_tokens=True)["input_ids"])
                if actual <= chosen_limit:
                    prepared[position] = shortened
                    break
                # Decode/re-encode is not always token-count preserving (for
                # example around punctuation/subword boundaries). Trim from
                # the original token prefix until the model input really fits.
                token_ids = token_ids[:-max(1, actual - chosen_limit)]
            else:
                raise ValueError("right truncation leaves no encodable input tokens")
    lengths_after = [len(model.tokenizer(prompt + text, add_special_tokens=True)["input_ids"])
                     for text in prepared]
    if chosen_limit and any(length > chosen_limit for length in lengths_after):
        raise RuntimeError("right-truncated embedding input still exceeds the token limit")
    encode_kwargs = {}
    if task is not None:
        encode_kwargs["task"] = task
    if prompt_name is not None:
        encode_kwargs["prompt_name"] = prompt_name
    vectors = model.encode(
        prepared,
        batch_size=batch_size,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=show_progress_bar,
        **encode_kwargs,
    )
    result = np.asarray(vectors, dtype=np.float32)
    if result.ndim != 2 or result.shape[0] != len(texts):
        raise RuntimeError("embedding model returned an invalid embedding matrix")
    if dimension is not None and result.shape[1] != dimension:
        raise RuntimeError(
            f"embedding model returned dimension {result.shape[1]}, expected {dimension}"
        )
    return result, {
        "requests": 0,
        "input_tokens": 0,
        "total_tokens": 0,
        "long_input_strategy": long_input_strategy,
        "max_input_tokens": chosen_limit,
        "truncated_inputs": len(oversized),
        "max_tokens_before": max(lengths, default=0),
        "max_tokens_after": max(lengths_after, default=0),
        "cpu_attention_backend": cpu_attention_backend,
    }
