"""Local NVIDIA Llama Nemotron Rerank 1B adapter."""

from __future__ import annotations

from typing import Any, Sequence

from .qwen3 import _torch_dtype

DEFAULT_MODEL = "nvidia/llama-nemotron-rerank-1b-v2"
PROMPT_VERSION = "nemotron-question-passage-v1"


def prompt_template(query: str, passage: str) -> str:
    return f"question:{query} \n \n passage:{passage}"


class NemotronReranker:
    backend = "nemotron"
    experiment_label = "nemotron_rerank_1b"

    def __init__(self, *, model: str = DEFAULT_MODEL, revision: str | None = None,
                 device: str | None = None, dtype: str = "auto", batch_size: int = 8,
                 max_length: int = 8192, tokenizer: Any | None = None,
                 sequence_model: Any | None = None) -> None:
        if batch_size <= 0 or max_length <= 0:
            raise ValueError("batch_size and max_length must be positive")
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError("Nemotron reranking requires: uv sync --extra dense") from exc
        self._torch = torch
        self.model, self.revision, self.dtype = model, revision, dtype
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.batch_size, self.max_length = batch_size, max_length
        load = {"revision": revision} if revision else {}
        self.tokenizer = tokenizer or AutoTokenizer.from_pretrained(
            model, trust_remote_code=True, padding_side="left", **load,
        )
        self.tokenizer.padding_side = "left"
        if self.tokenizer.pad_token_id is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        if sequence_model is None:
            kwargs = {**load, "trust_remote_code": True, "torch_dtype": _torch_dtype(torch, dtype)}
            if self.device == "auto":
                kwargs["device_map"] = "auto"
            sequence_model = AutoModelForSequenceClassification.from_pretrained(model, **kwargs)
            if self.device != "auto":
                sequence_model = sequence_model.to(self.device)
        if getattr(sequence_model.config, "pad_token_id", None) is None:
            sequence_model.config.pad_token_id = self.tokenizer.eos_token_id
        self._model = sequence_model.eval()

    def score_documents(self, query: str, documents: Sequence[str]) -> list[float]:
        scores: list[float] = []
        for start in range(0, len(documents), self.batch_size):
            texts = [prompt_template(query, doc) for doc in documents[start:start + self.batch_size]]
            inputs = self.tokenizer(texts, padding=True, truncation=True,
                                    return_tensors="pt", max_length=self.max_length)
            target = getattr(self._model, "device", self.device)
            inputs = {name: value.to(target) for name, value in inputs.items()}
            with self._torch.inference_mode():
                scores.extend(self._model(**inputs).logits.reshape(-1).float().cpu().tolist())
        return [float(score) for score in scores]

    def metadata(self) -> dict[str, Any]:
        return {"backend": self.backend, "name": self.experiment_label, "model": self.model,
                "revision": self.revision, "device": self.device, "dtype": self.dtype,
                "batch_size": self.batch_size, "max_length": self.max_length,
                "truncation": "tokenizer_right_truncation", "padding_side": "left",
                "prompt_version": PROMPT_VERSION,
                "prompt_format": "question:{query} \\n \\n passage:{document}",
                "score_method": "binary_classification_raw_logit"}

    def close(self) -> None:
        self._model = None
        self.tokenizer = None
