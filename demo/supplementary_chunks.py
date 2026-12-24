"""Part C of SUPPLEMENTARY_PROTOCOL.md: R+C with unaccented queries, and its time and storage cost.

Usage: uv run python supplementary_chunks.py
Output: results_chunks.json and cache/chunks/<dataset>.{npy,json} (chunks C and their E5 vectors).
"""
import json
import os
import time

import numpy as np

import core
from bm25 import BM25
from build_index import encode, load_e5
from supplementary import chunk_corpus, chunk_targets

FOLDER = os.path.join(core.CACHE, "chunks")
VARIANTS = ("R", "RC", "RE")


def main():
    os.makedirs(FOLDER, exist_ok=True)
    accented_runs, unaccented_runs = core.list_runs(), core.list_runs("unacc")
    model = load_e5()
    results = {}
    for dataset in core.DATASETS:
        index = core.load_index(dataset)
        doc_ids, texts, doc_vectors = list(index["doc_ids"]), list(index["texts"]), index["doc_vectors"]
        extractions = core.Units.load(dataset, doc_ids)
        chunk_texts, parents = chunk_corpus(texts, chunk_targets(extractions)[0])
        start = time.time()
        vectors = encode(model, chunk_texts, "passage: ", 64)
        encode_seconds = time.time() - start
        np.save(os.path.join(FOLDER, dataset + ".npy"), vectors)
        with open(os.path.join(FOLDER, dataset + ".json"), "w", encoding="utf-8") as f:
            json.dump([[doc_ids[i], text] for i, text in zip(parents, chunk_texts)], f, ensure_ascii=False)
        chunks = core.Units(vectors, parents, chunk_texts, len(doc_ids))
        bm25 = BM25([core.tokenize(text) for text in texts])
        position = {doc_id: i for i, doc_id in enumerate(doc_ids)}

        def search(vector, question, variant):
            dense, lexical = doc_vectors @ vector, bm25.scores(core.tokenize(question))
            if variant != "R":
                units = extractions if variant == "RE" else chunks
                dense = core.fuse_representations(dense, units.pool(vector)[0])
            return core.top_documents(core.fuse_lexical(dense, lexical), 10)

        queries = core.load_predictions(unaccented_runs[dataset, "p1-e5-bm25"])
        query_vectors = encode(model, [p["input"] for p in queries.values()], "query: ")
        records = []
        for (qid, p), vector in zip(queries.items(), query_vectors):
            gold = {position[x] for x in p["gold"] if x in position}
            records.append({"id": qid, "q": p["input"], "gold": sorted(gold),
                            **{v: core.rr10(list(search(vector, p["input"], v)), gold) for v in VARIANTS}})
        accented = core.load_predictions(accented_runs[dataset, "p1-e5-bm25"])
        questions = [p["input"] for p in accented.values()][:100]
        ms = {}
        for variant in VARIANTS:
            timings = []
            for question in questions[:10] + questions:  # the first ten are warm-up queries
                start = time.perf_counter()
                search(encode(model, [question], "query: ")[0], question, variant)
                timings.append(1000 * (time.perf_counter() - start))
            ms[variant] = {"p50": float(np.median(timings[10:])), "p95": float(np.percentile(timings[10:], 95))}
        results[dataset] = {"n_units": {"R": len(doc_ids), "C": len(chunk_texts), "E": len(extractions.texts)},
                            "MB": {"R": doc_vectors.nbytes / 1e6, "C": vectors.nbytes / 1e6,
                                   "E": extractions.vectors.size * 4 / 1e6},
                            "encode_seconds_C": encode_seconds, "ms": ms, "unaccented": records}
        print(dataset, {v: round(100 * np.mean([r[v] for r in records]), 2) for v in VARIANTS},
              f"chunk encoding {encode_seconds:.0f} s", {v: round(x["p50"], 1) for v, x in ms.items()}, flush=True)
        with open(os.path.join(core.HERE, "results_chunks.json"), "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
