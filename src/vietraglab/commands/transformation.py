"""Transformation stage handlers."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from ..data import (
    _column,
    _read_rows,
    load_prepared_dataset,
)
from ..observability import attach_execution_log
from ..retrieval import (
    PRESETS,
    encode_texts,
    resolve_embedding_contract,
)
from ..transformations import (
    MockLLMClient,
    OpenAIBatchJSONClient,
    OpenAIJSONClient,
    SourceDocument,
    SourceReference,
    TransformationConfig,
    TransformationIndex,
    TransformationRunner,
    WhitespaceTokenCounter,
    build_index_records,
    encode_mock,
    get_profile,
    load_transformation_index,
    retrieve_transformation,
    save_transformation_index,
    stable_hash,
    write_transformation_artifacts,
)
from ..transformations.models import IndexRecord
from .common import _dotenv_value, _output_dir


def _load_source_catalog(args: argparse.Namespace) -> list[SourceDocument]:
    if bool(args.source) == bool(args.prepared_dataset):
        raise ValueError("supply exactly one of --source or --prepared-dataset")
    if args.prepared_dataset:
        dataset, _ = load_prepared_dataset(args.prepared_dataset)
        sources = [SourceDocument(args.dataset, doc_id, text, source_file=str(Path(args.prepared_dataset).resolve()),
                                  source_record=str(position))
                   for position, (doc_id, text) in enumerate(zip(dataset.doc_ids, dataset.contexts))]
        if args.max_sources is not None:
            if args.max_sources <= 0:
                raise ValueError("--max-sources must be positive")
            sources = sources[:args.max_sources]
        return sources
    metadata_cols = tuple(item.strip() for item in args.metadata_cols.split(",") if item.strip())
    sources: list[SourceDocument] = []
    seen: set[str] = set()
    for row_number, row in enumerate(_read_rows(args.source)):
        text = _column(row, args.text_col).strip()
        if not text:
            continue
        parent = _column(row, args.id_col).strip()
        if not parent:
            raise ValueError(
                f"source row {row_number} has no {args.id_col!r}; refusing synthetic row IDs. "
                "Use --prepared-dataset to reuse prepare's frozen parent IDs."
            )
        title = _column(row, args.title_col).strip() if args.title_col else ""
        metadata = {key: _column(row, key) for key in metadata_cols if _column(row, key)}
        candidate = SourceDocument(
            dataset=args.dataset, parent_doc_id=parent, text=text, title=title or None,
            metadata=metadata, source_file=str(Path(args.source).resolve()), source_record=str(row_number),
        )
        if parent in seen:
            previous = next(source for source in sources if source.parent_doc_id == parent)
            if previous.text != candidate.text or previous.title != candidate.title or dict(previous.metadata) != dict(candidate.metadata):
                raise ValueError(f"duplicate source parent_doc_id {parent!r} has conflicting source content")
            continue
        seen.add(parent)
        sources.append(candidate)
    if not sources:
        raise ValueError("source file did not contain any non-empty source text")
    if args.max_sources is not None:
        if args.max_sources <= 0:
            raise ValueError("--max-sources must be positive")
        sources = sources[:args.max_sources]
    return sources


def _transform_counter(args: argparse.Namespace) -> WhitespaceTokenCounter:
    tokenizer_backend = getattr(args, "tokenizer_backend", "auto")
    explicit_tokenizer_model = getattr(args, "tokenizer_model", None)
    env_tokenizer_model = _dotenv_value("OPENAI_EMBEDDING_MODEL", getattr(args, "env_file", ".env"))
    tokenizer_model = explicit_tokenizer_model or env_tokenizer_model or args.model
    if tokenizer_backend == "auto" and getattr(args, "llm_backend", "mock") == "openai" and not explicit_tokenizer_model and env_tokenizer_model and env_tokenizer_model.startswith("text-embedding"):
        tokenizer_backend = "tiktoken"
    if tokenizer_backend == "tiktoken":
        from ..transformations.tokenizer import TiktokenTokenCounter
        return TiktokenTokenCounter(tokenizer_model, revision=args.tokenizer_revision)
    if tokenizer_backend == "huggingface" or explicit_tokenizer_model:
        try:
            from transformers import AutoTokenizer  # type: ignore
        except ImportError as exc:
            raise RuntimeError("transformers is required for --tokenizer-model") from exc
        tokenizer = AutoTokenizer.from_pretrained(tokenizer_model, revision=getattr(args, "tokenizer_revision", None))
        from ..transformations.tokenizer import TokenizerTokenCounter
        return TokenizerTokenCounter(tokenizer, revision=getattr(args, "tokenizer_revision", None) or tokenizer_model)
    return WhitespaceTokenCounter(special_tokens=args.special_tokens, revision=getattr(args, "tokenizer_revision", None) or "whitespace-v1")


def _transform(args: argparse.Namespace) -> None:
    sources = _load_source_catalog(args)
    profile = get_profile(args.dataset)
    llm_model = args.model or _dotenv_value("OPENAI_LLM_MODEL", args.env_file) or "mock-grounded-v1"
    counter = _transform_counter(args)
    if args.llm_backend == "openai" and isinstance(counter, WhitespaceTokenCounter):
        raise ValueError("production transformation requires an explicit embedding tokenizer; use --tokenizer-model or --tokenizer-backend tiktoken")
    embedding_tokenizer_model = args.tokenizer_model or _dotenv_value("OPENAI_EMBEDDING_MODEL", args.env_file)
    if isinstance(counter, WhitespaceTokenCounter):
        embedding_tokenizer_model = "mock-whitespace"
    is_e5 = "e5" in str(embedding_tokenizer_model).lower()
    embedding_prefix = args.embedding_prefix or ("passage: " if is_e5 else "")
    query_prefix = args.query_prefix or ("query: " if is_e5 else "")
    source_fingerprint = stable_hash([source.to_dict() for source in sources])
    destination = Path(args.output_dir) if args.output_dir else Path("eval/outputs/corpus-transformations") / args.dataset / source_fingerprint / args.transform_version
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Refuse an existing artifact before making paid requests; operational
    # checkpoint/cache/log files are allowed by the transformation writer.
    transient = {"checkpoint.sqlite", "checkpoint.sqlite-wal", "checkpoint.sqlite-shm", "cache", ".cache",
                 "execution.log.jsonl", "execution.status.json"}
    if destination.exists() and not args.force and any(path.name not in transient for path in destination.iterdir()):
        raise ValueError(f"transformation output {destination} is not empty; use a new version or --force")
    attach_execution_log(destination)
    checkpoint_path = args.checkpoint or str(Path(".cache/vietraglab/transformations/checkpoints") / args.dataset / source_fingerprint / f"{args.transform_version}.sqlite")
    cache_dir = args.cache_dir or str(Path(".cache/vietraglab/transformations") / args.dataset)
    model_settings = {}
    if args.temperature is not None:
        model_settings["temperature"] = args.temperature
    config = TransformationConfig(
        dataset=args.dataset, model=llm_model, transform_version=args.transform_version,
        embedding_limit=args.embedding_limit, embedding_prefix=embedding_prefix,
        llm_context_limit=args.llm_context_limit, llm_prompt_overhead_tokens=args.llm_prompt_overhead_tokens,
        max_retries=args.max_retries, max_validation_retries=args.max_validation_retries,
        max_consecutive_failures=args.max_consecutive_failures, retry_base_seconds=args.retry_base_seconds,
        checkpoint_path=checkpoint_path, cache_dir=cache_dir, allow_failures=args.allow_failures,
        model_settings=model_settings, tokenizer_revision=counter.revision,
        workers=args.workers, llm_mode=args.llm_mode, batch_poll_seconds=args.batch_poll_seconds,
        batch_state_path=args.batch_state,
    )
    if args.arm == "raw":
        from ..transformations.models import TransformationResult
        result = TransformationResult(sources, [], [], {}, usage={"requests": 0, "documents": len(sources)})
    else:
        if args.llm_backend == "openai" and not (args.model or _dotenv_value("OPENAI_LLM_MODEL", args.env_file)):
            raise ValueError("no LLM model supplied; set OPENAI_LLM_MODEL in --env-file or pass --model")
        if args.llm_mode == "batch" and args.llm_backend != "openai":
            raise ValueError("--llm-mode batch requires --llm-backend openai")
        if args.llm_backend == "mock":
            client = MockLLMClient()
        elif args.llm_mode == "batch":
            client = OpenAIBatchJSONClient(
                llm_model, api_key_env=args.openai_api_key_env, env_file=args.env_file, **model_settings,
            )
        else:
            client = OpenAIJSONClient(
                llm_model, api_key_env=args.openai_api_key_env, env_file=args.env_file, **model_settings,
            )
        result = TransformationRunner(profile, config, client, counter).transform(sources)
    result.manifest.update({
        "embedding_limit": args.embedding_limit, "embedding_prefix": embedding_prefix,
        "query_prefix": query_prefix, "embedding_tokenizer_model": embedding_tokenizer_model,
        "llm_tokenizer_model": args.llm_tokenizer_model or llm_model,
        "llm_tokenizer_revision": args.llm_tokenizer_revision or "unspecified",
        "llm_context_limit": args.llm_context_limit, "normalization": "none",
    })
    build_index_records(result, arm=args.arm, counter=counter, max_tokens=args.embedding_limit, embedding_prefix=embedding_prefix)
    write_transformation_artifacts(
        result, destination, dataset=args.dataset, transform_version=args.transform_version,
        profile_version=profile.prompt_version, schema_version=profile.schema_version, model=llm_model,
        model_settings=config.model_settings, tokenizer_revision=counter.revision,
        source_metadata={"source": str(Path(args.source or args.prepared_dataset).resolve()), "arm": args.arm}, force=args.force,
    )
    print(json.dumps({"output": str(destination), "arm": args.arm, "sources": len(sources), "extractions": len(result.extractions), "anchors": len(result.anchors), "failures": result.failures, "usage": result.usage}, ensure_ascii=False, indent=2))


def _read_transformation_records(run_dir: Path, arm: str) -> tuple[list[IndexRecord], dict[str, SourceDocument], dict]:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    with __import__("gzip").open(run_dir / "source_catalog.json.gz", "rt", encoding="utf-8") as stream:
        source_values = json.load(stream)
    sources = {value["parent_doc_id"]: SourceDocument(**value) for value in source_values}
    records: list[IndexRecord] = []
    path = run_dir / "representations" / "serialization-v2" / arm / "records.jsonl"
    if not path.exists():
        raise ValueError(f"transformation arm records not found: {path}")
    for line in path.read_text(encoding="utf-8").splitlines():
        value = json.loads(line)
        refs = tuple(SourceReference(**ref) for ref in value.pop("evidence_refs"))
        records.append(IndexRecord(evidence_refs=refs, **value))
    return records, sources, manifest


def _transform_index(args: argparse.Namespace) -> None:
    output = _output_dir(args.output_dir, force=args.force)
    attach_execution_log(output)
    run_dir = Path(args.run_dir)
    records, sources, manifest = _read_transformation_records(run_dir, args.arm)
    if manifest.get("failures"):
        raise ValueError("cannot index a transformation run with failed source documents; inspect failures.jsonl and rerun")
    if not records:
        raise ValueError(f"transformation arm {args.arm!r} has no records")
    preset = getattr(args, "embedding_preset", None)
    selected_backend = getattr(args, "dense_backend", None) or (
        PRESETS[preset].backend if preset else "sentence-transformers"
    )
    embedding_model = args.model or (
        PRESETS[preset].model_id if preset else None
    ) or _dotenv_value("OPENAI_EMBEDDING_MODEL", args.env_file)
    if selected_backend != "mock" and not embedding_model:
        raise ValueError("no embedding model supplied; set OPENAI_EMBEDDING_MODEL in --env-file or pass --model")
    embedding_model = embedding_model or "mock"
    # Serialization prefixes describe the transform artifact, not the target
    # embedding model.  Remove them before the selected model contract applies
    # its own document prefix (otherwise E5 is double-prefixed and Jina/AITeam
    # inherit an E5-specific literal prefix).
    serialization_prefix = str(manifest.get("embedding_prefix") or "")
    embedding_inputs = [
        record.embedding_text[len(serialization_prefix):]
        if serialization_prefix and record.embedding_text.startswith(serialization_prefix)
        else record.embedding_text
        for record in records
    ]
    telemetry: dict[str, object] = {}
    contract = None
    if selected_backend == "mock":
        embeddings = encode_mock(embedding_inputs, dimension=args.embedding_dimension or 32)
        telemetry = {"backend": "mock", "cache_hit": False}
    else:
        contract = resolve_embedding_contract(
            preset=preset, backend=selected_backend, model_id=embedding_model,
            revision=getattr(args, "model_revision", None),
            code_revision=getattr(args, "code_revision", None),
            dimension=args.embedding_dimension,
            max_length=getattr(args, "embedding_max_length", None),
            long_input_strategy=getattr(args, "embedding_long_input_strategy", "error"),
        )
        embeddings = encode_texts(
            embedding_inputs, model_name=contract.model_id, batch_size=args.batch_size,
            device=args.device, backend=contract.backend, openai_api_key_env=args.openai_api_key_env,
            env_file=args.env_file, cache_dir=args.embedding_cache_dir, dimension=args.embedding_dimension,
            max_input_tokens=args.openai_max_input_tokens, max_batch_tokens=args.openai_max_batch_tokens,
            max_retries=args.openai_max_retries, telemetry=telemetry,
            contract=contract, role="document",
        )
    index = TransformationIndex(
        tuple(records), embeddings, sources,
        {"version": 2 if contract else 1, "dataset": manifest["dataset"], "arm": args.arm,
         "model_name": contract.model_id if contract else embedding_model,
         "dense_backend": contract.backend if contract else selected_backend,
         "embedding_contract": contract.to_dict() if contract else None,
         "dimension": int(embeddings.shape[1]),
         "source_fingerprint": manifest["source_fingerprint"], "transform_fingerprint": manifest["transform_fingerprint"],
         "embedding_prefix": contract.document_prefix if contract else manifest.get("embedding_prefix", ""),
         "query_prefix": contract.query_prefix if contract else manifest.get("query_prefix", ""),
         "serialization_embedding_prefix": manifest.get("embedding_prefix", ""),
         "embedding_tokenizer_model": manifest.get("embedding_tokenizer_model"),
         "embedding_tokenizer_revision": manifest.get("embedding_tokenizer_revision"),
         "llm_tokenizer_model": manifest.get("llm_tokenizer_model"), "llm_tokenizer_revision": manifest.get("llm_tokenizer_revision"),
         "llm_context_limit": manifest.get("llm_context_limit"), "embedding_limit": manifest.get("embedding_limit"),
         "serialization_version": manifest.get("serialization_version"), "normalization": manifest.get("normalization", "none"),
         "embedding_cache": telemetry, "created_at": datetime.now(timezone.utc).isoformat()},
    )
    save_transformation_index(index, output)
    print(json.dumps({"output": str(output), "records": len(records), "arm": args.arm, "embedding": telemetry}, ensure_ascii=False, indent=2))


def _transform_rag(args: argparse.Namespace) -> None:
    extraction = load_transformation_index(args.extraction_index) if args.extraction_index else None
    anchors = load_transformation_index(args.anchor_index) if args.anchor_index else None
    if extraction is None and anchors is None:
        raise ValueError("provide --extraction-index and/or --anchor-index")
    first = extraction or anchors
    queries = [line.strip() for line in Path(args.query_file).read_text(encoding="utf-8").splitlines() if line.strip()]
    model = str(first.metadata.get("model_name") or args.model or "")
    if not model:
        raise ValueError("index manifest has no model_name; pass --model")
    backend = str(first.metadata.get("dense_backend") or args.dense_backend)
    query_prefix = str(first.metadata.get("query_prefix") or "")
    if backend == "mock":
        vectors = encode_mock([query_prefix + query for query in queries], dimension=int(first.metadata["dimension"]))
    else:
        vectors = encode_texts(
            queries, model_name=model, batch_size=args.batch_size, backend=backend, prefix=query_prefix,
            device=args.device, cache_dir=args.embedding_cache_dir, openai_api_key_env=args.openai_api_key_env,
            env_file=args.env_file, dimension=int(first.metadata["dimension"]), max_input_tokens=args.openai_max_input_tokens,
            max_batch_tokens=args.openai_max_batch_tokens, max_retries=args.openai_max_retries,
        )
    results = retrieve_transformation(extraction, anchors, vectors, candidate_k=args.candidate_k)
    payload = []
    for query, row in zip(queries, results):
        payload.append({"query": query, "results": [{"parent_doc_id": item.parent_doc_id, "score": item.score, "channels": list(item.channels), "evidence": [{"reference": ref.to_dict(), "text": text} for ref, text in item.evidence]} for item in row]})
    print(json.dumps(payload, ensure_ascii=False, indent=2))
