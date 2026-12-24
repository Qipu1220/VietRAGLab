"""Two supplementary experiments, see SUPPLEMENTARY_PROTOCOL.md: chunking control and unseen queries.

Usage: uv run python supplementary.py [--count]     (--count: only count the unseen queries)
Output: results_supplementary.json (RR@10 of every variant for each query).
"""
import collections
import json
import os
import random
import re
import sys
import time

import numpy as np

import core
from bm25 import BM25

SENTENCE = re.compile(r"(?<=[.!?;:])\s+|\n+")


def normalize_question(text):
    return core.dedup_key(text).lower()


def unseen_queries(dataset, texts, queries, limit=1000):
    """Source questions whose context is indexed but which are not in the evaluation sample."""
    import tiktoken
    encoding = tiktoken.get_encoding("cl100k_base")
    position = {core.dedup_key(text): i for i, text in enumerate(texts)}
    known = {normalize_question(p["input"]) for p in queries.values()}
    groups = collections.OrderedDict()
    for row in core.read_source(dataset):
        context, question = row["context"], normalize_question(row["question"])
        if not question or question in known:
            continue
        tokens = encoding.encode(context, disallowed_special=()) if len(context) > core.MAX_TOKENS else []
        if len(tokens) > core.MAX_TOKENS:
            context = encoding.decode(tokens[:core.MAX_TOKENS])
        i = position.get(core.dedup_key(context))
        if i is not None:
            groups.setdefault(question, [row["question"].strip(), set()])[1].add(i)
    unseen = list(groups.values())
    if len(unseen) > limit:
        unseen = random.Random(42).sample(unseen, limit)
    return unseen, len(groups)


def split_chunks(text, target):
    """Merge consecutive sentences until `target` words; hard-split sentences longer than twice the target."""
    chunks, current = [], []
    for sentence in SENTENCE.split(text):
        words = sentence.split()
        while len(words) > 2 * target:
            if current:
                chunks.append(current)
                current = []
            chunks.append(words[:target])
            words = words[target:]
        current = current + words
        if len(current) >= target:
            chunks.append(current)
            current = []
    if current:
        chunks.append(current)
    return [" ".join(words) for words in chunks]


def chunk_targets(extractions):
    """Target chunk length of each document (mean length of its extractions) and the dataset mean."""
    lengths = collections.defaultdict(list)
    for parent, text in zip(extractions.parents, extractions.texts):
        lengths[parent].append(len(text.split()))
    mean = np.mean([x for values in lengths.values() for x in values])
    return [max(1, round(np.mean(lengths[i]) if i in lengths else mean)) for i in range(extractions.n_docs)], mean


def chunk_corpus(texts, targets):
    """All chunks of a corpus and the document number of each chunk."""
    chunks, parents = [], []
    for i, (text, target) in enumerate(zip(texts, targets)):
        pieces = split_chunks(text, target)
        chunks += pieces
        parents += [i] * len(pieces)
    return chunks, parents


def main():
    count_only = "--count" in sys.argv
    runs = core.list_runs()
    if not count_only:
        from build_index import encode, load_e5
        model = load_e5()
    results = {}
    for dataset in core.DATASETS:
        start = time.time()
        index = core.load_index(dataset)
        doc_ids, texts, doc_vectors = list(index["doc_ids"]), list(index["texts"]), index["doc_vectors"]
        queries = core.load_predictions(runs[dataset, "p1-e5-bm25"])
        unseen, n_unseen = unseen_queries(dataset, texts, queries)
        print(dataset, "unseen queries:", n_unseen, "used:", len(unseen), flush=True)
        if count_only:
            continue
        extractions = core.Units.load(dataset, doc_ids)
        targets, mean_length = chunk_targets(extractions)
        chunk_texts, parents = chunk_corpus(texts, targets)
        chunks = core.Units(encode(model, chunk_texts, "passage: ", 64), parents, chunk_texts, len(doc_ids))
        bm25 = BM25([core.tokenize(text) for text in texts])
        position = {doc_id: i for i, doc_id in enumerate(doc_ids)}
        query_ids = list(index["query_ids"])
        sets = {"main": ([(qid, p["input"], {position[g] for g in p["gold"] if g in position})
                          for qid, p in queries.items()],
                         index["query_vectors"][[query_ids.index(qid) for qid in queries]])}
        if len(unseen) >= 100:
            sets["unseen"] = ([(f"unseen-{j}", question, gold) for j, (question, gold) in enumerate(unseen)],
                              encode(model, [question for question, _ in unseen], "query: "))
        results[dataset] = {"n_units_C": len(chunk_texts), "n_units_E": len(extractions.texts), "n_unseen_total": n_unseen,
                            "mean_length_C": float(np.mean([len(x.split()) for x in chunk_texts])),
                            "mean_length_E": float(mean_length), "sets": {}}
        for name, (items, vectors) in sets.items():
            records = []
            for (qid, question, gold), vector in zip(items, vectors):
                raw, lexical = doc_vectors @ vector, bm25.scores(core.tokenize(question))
                variants = {"R": raw, "RE": core.fuse_representations(raw, extractions.pool(vector)[0]),
                            "RC": core.fuse_representations(raw, chunks.pool(vector)[0])}
                records.append({"id": qid, "q": question, "gold": sorted(int(x) for x in gold),
                                **{v: core.rr10(list(core.top_documents(core.fuse_lexical(dense, lexical), 10)), gold)
                                   for v, dense in variants.items()}})
            results[dataset]["sets"][name] = records
        print(f"  done in {time.time() - start:.0f} s, {len(chunk_texts)} chunks, {len(extractions.texts)} extractions",
              flush=True)
        with open(os.path.join(core.HERE, "results_supplementary.json"), "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
