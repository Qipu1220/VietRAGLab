"""Local Qwen3 causal-LM reranker following the official Transformers recipe."""

from __future__ import annotations

from typing import Any, Sequence

DEFAULT_MODEL = "Qwen/Qwen3-Reranker-0.6B"
MODEL_CARD_URL = "https://huggingface.co/Qwen/Qwen3-Reranker-0.6B"
DEFAULT_INSTRUCTION = "Given a web search query, retrieve relevant passages that answer the query"
PROMPT_VERSION = "qwen3-reranker-transformers-v1"
PREFIX = (
    '<|im_start|>system\nJudge whether the Document meets the requirements based on the Query '
    'and the Instruct provided. Note that the answer can only be "yes" or "no".<|im_end|>\n'
    '<|im_start|>user\n'
)
SUFFIX = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"


def format_instruction(instruction: str, query: str, document: str) -> str:
    return f"<Instruct>: {instruction}\n<Query>: {query}\n<Document>: {document}"


def _torch_dtype(torch: Any, name: str) -> Any:
    aliases = {"auto": "auto", "float32": torch.float32, "fp32": torch.float32,
               "float16": torch.float16, "fp16": torch.float16,
               "bfloat16": torch.bfloat16, "bf16": torch.bfloat16}
    try:
        return aliases[name.lower()]
    except KeyError:
        raise ValueError("dtype must be auto, float32, float16 or bfloat16") from None


class Qwen3Reranker:
    """Scores documents by P(`yes`) over the final `yes`/`no` token logits."""

    backend = "qwen3"
    experiment_label = "qwen3_reranker_0_6b"

    def __init__(self, *, model: str = DEFAULT_MODEL, revision: str | None = None,
                 device: str | None = None, dtype: str = "auto", batch_size: int = 8,
                 max_length: int = 8192, instruction: str = DEFAULT_INSTRUCTION,
                 tokenizer: Any | None = None, causal_model: Any | None = None) -> None:
        if batch_size <= 0 or max_length <= 0:
            raise ValueError("batch_size and max_length must be positive")
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError("Qwen3 reranking requires: uv sync --extra dense") from exc
        self._torch = torch
        self.model = model
        self.revision = revision
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.dtype = dtype
        self.batch_size = batch_size
        self.max_length = max_length
        self.instruction = instruction
        load = {"revision": revision} if revision else {}
        self.tokenizer = tokenizer or AutoTokenizer.from_pretrained(
            model, padding_side="left", **load,
        )
        self.tokenizer.padding_side = "left"
        if self.tokenizer.pad_token_id is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.prefix_tokens = self.tokenizer.encode(PREFIX, add_special_tokens=False)
        self.suffix_tokens = self.tokenizer.encode(SUFFIX, add_special_tokens=False)
        self.yes_token_id = self._single_token("yes")
        self.no_token_id = self._single_token("no")
        self.content_max_length = max_length - len(self.prefix_tokens) - len(self.suffix_tokens)
        if self.content_max_length <= 0:
            raise ValueError("max_length is too small for the required Qwen3 prompt prefix/suffix")
        if causal_model is None:
            kwargs = {**load, "torch_dtype": _torch_dtype(torch, dtype)}
            if self.device == "auto":
                kwargs["device_map"] = "auto"
            causal_model = AutoModelForCausalLM.from_pretrained(model, **kwargs)
            if self.device != "auto":
                causal_model = causal_model.to(self.device)
        self._model = causal_model.eval()

    def _single_token(self, text: str) -> int:
        ids = self.tokenizer.encode(text, add_special_tokens=False)
        if len(ids) != 1:
            raise RuntimeError(f"Qwen3 label {text!r} must map to exactly one token, got {ids}")
        token_id = int(self.tokenizer.convert_tokens_to_ids(text))
        if token_id != int(ids[0]):
            raise RuntimeError(f"Qwen3 label token {text!r} is inconsistent with tokenizer encoding")
        return token_id

    def _prepare_batch(self, query: str, documents: Sequence[str]) -> dict[str, Any]:
        pairs = [format_instruction(self.instruction, query, doc) for doc in documents]
        encoded = self.tokenizer(
            pairs, padding=False, truncation="longest_first", return_attention_mask=False,
            max_length=self.content_max_length,
        )
        encoded["input_ids"] = [self.prefix_tokens + ids + self.suffix_tokens
                                for ids in encoded["input_ids"]]
        inputs = self.tokenizer.pad(encoded, padding=True, return_tensors="pt",
                                    max_length=self.max_length)
        target = getattr(self._model, "device", self.device)
        return {name: value.to(target) for name, value in inputs.items()}

    def score_documents(self, query: str, documents: Sequence[str]) -> list[float]:
        scores: list[float] = []
        for start in range(0, len(documents), self.batch_size):
            inputs = self._prepare_batch(query, documents[start:start + self.batch_size])
            with self._torch.inference_mode():
                final = self._model(**inputs).logits[:, -1, :]
                binary = self._torch.stack(
                    [final[:, self.no_token_id], final[:, self.yes_token_id]], dim=1,
                )
                scores.extend(self._torch.softmax(binary.float(), dim=1)[:, 1].cpu().tolist())
        return [float(score) for score in scores]

    def metadata(self) -> dict[str, Any]:
        return {"backend": self.backend, "name": self.experiment_label, "model": self.model,
                "model_card": MODEL_CARD_URL,
                "revision": self.revision, "device": self.device, "dtype": self.dtype,
                "batch_size": self.batch_size, "max_length": self.max_length,
                "content_max_length": self.content_max_length,
                "truncation": "content_longest_first_reserving_prefix_and_suffix",
                "padding_side": "left", "instruction": self.instruction,
                "prompt_version": PROMPT_VERSION,
                "prompt_format": "<Instruct>: {instruction}\\n<Query>: {query}\\n<Document>: {document}",
                "chat_prefix": PREFIX, "assistant_suffix": SUFFIX,
                "score_method": "softmax_yes_over_final_yes_no_logits",
                "yes_token_id": self.yes_token_id, "no_token_id": self.no_token_id}

    def close(self) -> None:
        self._model = None
        self.tokenizer = None
