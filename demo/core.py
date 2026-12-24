"""Retrieval core of the demo.

Rebuilds the q1000 corpora of the main campaign from the ViRE source files and the saved
query lists, then computes BM25, E5 and E5+BM25 as described in Section 3.5 of the thesis.
"""
import csv
import functools
import gzip
import hashlib
import json
import os
import re
import sys
import unicodedata

import numpy as np

csv.field_size_limit(sys.maxsize)
HERE = os.path.dirname(os.path.abspath(__file__))
EXPORT = os.environ.get("VIETRAGLAB_EXPORT", os.path.join(HERE, "..", "export"))
USED_RUNS = os.path.join(HERE, "..", "analysis", "Tables", "used_runs.tsv")
SOURCE = os.path.join(HERE, "source_data", "data")
CACHE = os.path.join(HERE, "cache")
RANKINGS = os.path.join(HERE, "rankings")  # compact copy of the saved rankings, written by export_rankings.py
FULL = "p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25"

# Source files in the ViRE repository, commit dfd092cf
DATASETS = {
    "CSConDa": "CSConDa.csv", "EduCoQA": "EduCoQA.csv", "VlogQA": "VlogQA_2.csv",
    "ViRe4MRC": "ViRe4MRC_v2.csv", "ViRHE4QA": "ViRHE4QA_v2.csv", "ALQAC": "ALQAC.csv",
    "ZaloLegalQA": "ZaloLegalQA/dataset.csv", "ViNewsQA": "ViNewsQA.csv",
    "ViMedAQA": "ViMedAQA_v2.csv", "UIT-ViQuAD": "UIT-ViQuAD2.csv",
}
MAX_TOKENS = 8192
_CTRL = re.compile(r"[\x00-\x1F\x7F]")
_TOK = re.compile(r"[0-9A-Za-zÀ-ỹ_]+")


def tokenize(text):
    return _TOK.findall((text or "").lower())


def dedup_key(text):
    """ViRE deduplication key: NFKC, no control or zero-width characters, collapsed whitespace."""
    text = _CTRL.sub("", unicodedata.normalize("NFKC", text))
    for ch in "\u200b\u200c\u200d\ufeff":
        text = text.replace(ch, "")
    return re.sub(r"\s+", " ", text.strip())


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_source(dataset):
    with open(os.path.join(SOURCE, DATASETS[dataset]), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def list_runs(campaign="orig"):
    """{(dataset, configuration): run_id} of a campaign, read from Tables/used_runs.tsv.

    Without that file, the compact copies in rankings/ are used and run_id is the pair
    (dataset, configuration). They only cover the main campaign ("orig").
    """
    if not os.path.exists(USED_RUNS):
        if campaign != "orig":
            raise FileNotFoundError(f"{USED_RUNS} is required for campaign {campaign!r}")
        return {(d, c): (d, c) for d in DATASETS for c in compact_rankings(d)["rankings"]}
    runs = {}
    with open(USED_RUNS, encoding="utf-8") as f:
        for line in f:
            description, run_id = line.rstrip("\n").split("\t")
            parts = description.split(" / ")
            if len(parts) == 3 and parts[0] == campaign:
                runs[parts[1], parts[2]] = run_id
    return runs


@functools.lru_cache(maxsize=None)
def compact_rankings(dataset):
    with gzip.open(os.path.join(RANKINGS, dataset + ".json.gz"), "rt", encoding="utf-8") as f:
        return json.load(f)


def _compact_predictions(dataset, config):
    """The compact copy holds no text: original questions are looked up in the ViRE file by row number.

    Rewritten queries are not released, so `input` is None for configurations that use them.
    """
    data = compact_rankings(dataset)
    source = read_source(dataset)
    rewritten = "reformulated" in config
    return {qid: {"id": qid, "input": None if rewritten else source[row]["question"], "gold": gold, "pred": pred}
            for qid, row, gold, pred in zip(data["id"], data["row"], data["gold"], data["rankings"][config])}


def load_predictions(run_id):
    if isinstance(run_id, tuple):
        return _compact_predictions(*run_id)
    with open(os.path.join(EXPORT, "runs", run_id, "pred_eval.jsonl"), encoding="utf-8") as f:
        return {record["id"]: record for record in map(json.loads, f)}


def rr10(ranking, gold):
    """Reciprocal rank of the first relevant document within the top ten."""
    return next((1 / i for i, doc_id in enumerate(ranking[:10], 1) if doc_id in gold), 0.0)


def load_corpus(dataset, queries):
    """Return (document IDs, texts, number of questions matched to the source) in saved sample order."""
    import tiktoken
    encoding = tiktoken.get_encoding("cl100k_base")
    source = read_source(dataset)
    corpus_ids = {x for p in queries.values() for x in p["pred"] + p["gold"]} | {""}
    # A query ID is either a row index or an ID column, depending on the dataset:
    # keep the interpretation that matches the most questions.
    candidates = [{str(i): row for i, row in enumerate(source)}]
    for column in ("qid", "id"):
        if column in source[0]:  # repeated IDs (ZaloLegalQA): keep the first row whose document was indexed
            by_id = {}
            for i, row in enumerate(source):
                if row[column] not in by_id or by_id[row[column]].get("doc_id", "") not in corpus_ids:
                    by_id[row[column]] = row
                by_id[f"{row[column]}#source-row-{i}"] = row
            candidates.append(by_id)
    matches = [sum(qid in by_id and by_id[qid]["question"].strip() == p["input"].strip()
                   for qid, p in queries.items()) for by_id in candidates]
    row_of = candidates[matches.index(max(matches))]
    doc_ids, texts, seen = [], [], set()
    first_gold = [p["gold"][0] for p in queries.values()]
    selected = [row_of[qid] for qid in queries]
    present = {row.get("doc_id") for row in selected}
    for row in source:  # add indexed documents that no sampled question points to
        if row.get("doc_id") in corpus_ids - present - {""}:
            present.add(row["doc_id"])
            selected.append(row)
    for i, row in enumerate(selected):
        context = row["context"]
        tokens = encoding.encode(context, disallowed_special=())
        if len(tokens) > MAX_TOKENS:
            context = encoding.decode(tokens[:MAX_TOKENS])
        key = dedup_key(context)
        if key not in seen:
            seen.add(key)
            doc_ids.append(row.get("doc_id") or first_gold[i])
            texts.append(context)
    return doc_ids, texts, max(matches)


def load_index(dataset):
    """Arrays written by build_index.py: doc_ids, texts, doc_vectors, query_vectors, query_ids."""
    return np.load(os.path.join(CACHE, dataset + ".npz"), allow_pickle=True)


def minmax(scores):
    """Min-max over finite scores. Documents missing from a channel stay at -inf."""
    finite = np.isfinite(scores)
    out = np.full(len(scores), -np.inf)
    if finite.any():
        low, high = scores[finite].min(), scores[finite].max()
        out[finite] = 0.0 if high - low <= 0 else (scores[finite] - low) / (high - low)
    return out


def finite_sum(channels, weights):
    """Weighted sum that skips missing channels (equation eq:finite of the thesis)."""
    out, present = np.zeros(len(channels[0])), np.zeros(len(channels[0]), dtype=bool)
    for scores, weight in zip(channels, weights):
        finite = np.isfinite(scores)
        out[finite] += weight * scores[finite]
        present |= finite
    out[~present] = -np.inf
    return out


class Units:
    """Short units of the documents with their E5 vectors.

    cache/extractions: generated extractions E of the main campaign, copied from its outputs.
    cache/chunks: chunks C cut from the original text by build_chunks.py or supplementary_chunks.py.
    """

    def __init__(self, vectors, parents, texts, n_docs):
        self.vectors, self.parents, self.texts, self.n_docs = vectors, np.array(parents), texts, n_docs
        if len(vectors) != len(texts):
            raise ValueError("the numbers of vectors and texts differ")

    @classmethod
    def load(cls, dataset, doc_ids, folder="extractions"):
        base = os.path.join(CACHE, folder, dataset)
        with open(base + ".json", encoding="utf-8") as f:
            records = json.load(f)
        position = {doc_id: i for i, doc_id in enumerate(doc_ids)}
        return cls(np.load(base + ".npy").astype(np.float32), [position[d] for d, _ in records],
                   [text for _, text in records], len(doc_ids))

    @staticmethod
    def available(dataset, folder="extractions"):
        return all(os.path.exists(os.path.join(CACHE, folder, dataset + ext)) for ext in (".npy", ".json"))

    def pool(self, query_vector):
        """Best unit score of each document, and the score of every unit."""
        unit_scores = self.vectors @ query_vector
        out = np.full(self.n_docs, -np.inf)
        np.maximum.at(out, self.parents, unit_scores)
        return out, unit_scores

    def best_text(self, doc, unit_scores):
        """The unit of document number `doc` closest to the query, or None."""
        units = np.flatnonzero(self.parents == doc)
        return self.texts[units[np.argmax(unit_scores[units])]] if len(units) else None


def fuse_representations(raw, units):
    """Dense channel of R+E and R+C: two representations with equal weights after normalization."""
    return finite_sum([minmax(raw), minmax(units)], [0.5, 0.5])


def fuse_lexical(dense, bm25):
    """Final fusion: 0.7 dense + 0.3 BM25 after min-max normalization."""
    return finite_sum([minmax(dense), minmax(bm25)], [0.7, 0.3])


def top_documents(scores, k=100):
    return np.argsort(-scores, kind="stable")[:k]
