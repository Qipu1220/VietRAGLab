"""Common lossless segmentation checked against actual encoder input contracts."""

import json
from functools import lru_cache
from pathlib import Path

from ..retrieval.presets import resolve_embedding_contract
from .models import stable_hash
from .tokenizer import TiktokenTokenCounter


class EncoderBudget:
    def __init__(self, models=("e5", "openai", "aiteamvn", "jina"), limit=512):
        self.limit, self.encoders = limit, {}
        for model in models:
            contract = resolve_embedding_contract(preset=model)
            prompt = ""
            if contract.backend == "openai":
                tokenizer = TiktokenTokenCounter(contract.model_id)
                revision = tokenizer.revision
                count = tokenizer.count
                native_limit = contract.max_length
            else:
                from huggingface_hub import snapshot_download
                from transformers import AutoTokenizer
                snapshot = Path(snapshot_download(contract.model_id, revision=contract.revision, local_files_only=True))
                tokenizer = AutoTokenizer.from_pretrained(str(snapshot), local_files_only=True,
                                                          trust_remote_code=contract.trust_remote_code)
                settings_path = snapshot / "config_sentence_transformers.json"
                settings = json.loads(settings_path.read_text()) if settings_path.exists() else {}
                prompt_name = contract.document_prompt_name or settings.get("default_prompt_name")
                if prompt_name:
                    prompt = settings["prompts"][prompt_name]
                bert_path = snapshot / "sentence_bert_config.json"
                native_limit = contract.max_length or (
                    json.loads(bert_path.read_text()).get("max_seq_length") if bert_path.exists() else tokenizer.model_max_length)
                revision = snapshot.name
                def count(value, add_special_tokens=True, tok=tokenizer):
                    return len(tok.encode(value, add_special_tokens=add_special_tokens))
            maximum = min(limit, int(native_limit))
            self.encoders[model] = (count, prompt + contract.document_prefix, maximum,
                {"model": contract.model_id, "revision": revision, "prefix": contract.document_prefix,
                 "prompt": prompt, "limit": maximum, "special_tokens": True})
        self.revision = "common-encoder-budget-v1:" + stable_hash(self.contract)

    @property
    def contract(self):
        return {name: value[3] for name, value in self.encoders.items()}

    @lru_cache(maxsize=16384)
    def count(self, text, *, add_special_tokens=True):
        # Scaling accommodates encoders with a smaller declared budget.
        return max((fn(prefix + text, add_special_tokens=add_special_tokens) * self.limit + maximum - 1) // maximum
                   for fn, prefix, maximum, _ in self.encoders.values())

    def validate(self, records, model):
        fn, prefix, maximum, meta = self.encoders[model]
        lengths = [fn(prefix + record.embedding_text, add_special_tokens=True) for record in records]
        bad = [r.index_record_id for r, length in zip(records, lengths) if length > maximum]
        if bad:
            raise ValueError(f"{model}: transformed inputs exceed actual token budget; refusing truncation: {bad[:5]}")
        return {"version": "actual-encoder-no-loss-v1", **meta, "records": len(records),
                "max_tokens": max(lengths, default=0), "overlong_records": 0,
                "long_input_strategy": "error", "texts_sha256": stable_hash([r.embedding_text for r in records])}
