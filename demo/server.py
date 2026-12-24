"""Demo server (standard library + local E5).

Usage: uv run python server.py [port]     then open http://127.0.0.1:8017
API:   GET  /api/datasets                       datasets, methods and page texts
       GET  /api/samples?dataset=..&search=..   sample queries
       POST /api/search {dataset, query, methods: [a, b], k, query_id?}

All texts shown to the user are Vietnamese and live in static/strings.vi.json.
"""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import core
from bm25 import BM25

with open(os.path.join(core.HERE, "static", "strings.vi.json"), encoding="utf-8") as _f:
    STRINGS = json.load(_f)
TEXT = STRINGS["server"]
MAX_QUERY_CHARS = 2000
# method: (display name, matching configuration of the main campaign)
LIVE = {
    "bm25": ("BM25", "p1-bm25"),
    "e5": ("E5", "p1-e5-dense"),
    "e5-bm25": ("E5+BM25", "p1-e5-bm25"),
    "re": (TEXT["method_re"], "p3-e5-raw-extraction-original-bm25"),
    "rc": (TEXT["method_rc"], None),  # not part of the main campaign, see supplementary.py
}
# methods that use short units: folder in cache/
UNIT_FOLDERS = {"re": "extractions", "rc": "chunks"}
SAVED = {
    "saved-q": (TEXT["method_saved_q"], "p2-e5-raw-reformulated-bm25"),
    "saved-full": (TEXT["method_saved_full"], core.FULL),
}
METHODS = {**LIVE, **SAVED}


class InputError(ValueError):
    pass


def supplementary_mrr(dataset):
    """MRR@10 of R+C on the queries of the main campaign, from results_supplementary.json."""
    with open(os.path.join(core.HERE, "results_supplementary.json"), encoding="utf-8") as f:
        records = json.load(f)[dataset]["sets"]["main"]
    return 100 * sum(r["RC"] for r in records) / len(records)


class Collection:
    """Corpus and indexes of one dataset, loaded on first use."""

    def __init__(self, dataset, runs):
        index = core.load_index(dataset)
        self.doc_vectors = index["doc_vectors"]
        self.doc_ids, self.texts = index["doc_ids"].tolist(), index["texts"].tolist()
        self.bm25 = BM25([core.tokenize(text) for text in self.texts])
        self.position = {doc_id: i for i, doc_id in enumerate(self.doc_ids)}
        self.units = {method: core.Units.load(dataset, self.doc_ids, folder)
                      for method, folder in UNIT_FOLDERS.items() if core.Units.available(dataset, folder)}
        self.saved, self.mrr = {}, {}
        for method, (_, config) in METHODS.items():
            if config is None:
                self.mrr[method] = supplementary_mrr(dataset)
                continue
            predictions = core.load_predictions(runs[dataset, config])
            self.mrr[method] = (100 * sum(core.rr10(p["pred"], p["gold"]) for p in predictions.values())
                                / len(predictions))
            if method in SAVED:
                self.saved[method] = predictions
            if method == "bm25":
                self.queries = predictions
        # Several query IDs can share the same text but have different relevant documents, so keep every ID.
        self.ids_by_text = {}
        for qid, p in self.queries.items():
            self.ids_by_text.setdefault(p["input"].strip(), []).append(qid)

    def resolve_id(self, query, query_id):
        """Return (query ID or None, IDs with the same text but different relevant documents)."""
        if query_id is not None:
            if query_id not in self.queries or self.queries[query_id]["input"].strip() != query:
                raise InputError(TEXT["id_mismatch"])
            return query_id, []
        same_text = self.ids_by_text.get(query, [])
        if len({tuple(sorted(self.queries[i]["gold"])) for i in same_text}) > 1:
            return None, same_text
        return (same_text[0] if same_text else None), []


class SearchService:
    def __init__(self, model=None):
        self.runs = core.list_runs()
        self.collections, self.model = {}, model
        self.lock = threading.Lock()

    def datasets(self):
        return [d for d in core.DATASETS if os.path.exists(os.path.join(core.CACHE, d + ".npz"))]

    def collection(self, dataset):
        if dataset not in self.datasets():
            raise InputError(TEXT["unknown_dataset"])
        with self.lock:
            if dataset not in self.collections:
                self.collections[dataset] = Collection(dataset, self.runs)
        return self.collections[dataset]

    def encode(self, query):
        with self.lock:
            if self.model is None:
                import build_index
                self.model = build_index.load_e5()
            return self.model.encode(["query: " + query], normalize_embeddings=True,
                                     convert_to_numpy=True, show_progress_bar=False)[0]

    def samples(self, dataset, search="", limit=30):
        search = search.strip().lower()
        return [{"id": qid, "query": p["input"]} for qid, p in self.collection(dataset).queries.items()
                if search in p["input"].lower() or search == qid.lower()][:limit]

    def search(self, dataset, query, methods, k=10, query_id=None):
        if not isinstance(query, str) or not query.strip():
            raise InputError(TEXT["empty_query"])
        if len(query) > MAX_QUERY_CHARS:
            raise InputError(TEXT["query_too_long"].format(limit=MAX_QUERY_CHARS))
        if not isinstance(methods, list) or not 1 <= len(methods) <= 4:
            raise InputError(TEXT["method_count"])
        if any(not isinstance(m, str) or m not in METHODS for m in methods):
            raise InputError(TEXT["unknown_method"])
        if isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= 100:
            raise InputError(TEXT["invalid_k"])
        if query_id is not None and not isinstance(query_id, str):
            raise InputError(TEXT["id_not_string"])
        collection, query = self.collection(dataset), query.strip()
        qid, same_text = collection.resolve_id(query, query_id)
        gold = collection.queries[qid]["gold"] if qid else []
        start = time.perf_counter()
        vector = self.encode(query) if any(m in LIVE and m != "bm25" for m in methods) else None
        encode_ms = 1000 * (time.perf_counter() - start)
        return {"dataset": dataset, "query": query, "query_id": qid, "gold": gold, "n_documents": len(collection.doc_ids),
                "same_text_ids": [{"id": i, "gold": collection.queries[i]["gold"]} for i in same_text],
                "results": [self._live(collection, query, vector, encode_ms, gold, m, k) if m in LIVE
                            else self._saved(collection, qid, same_text, gold, m, k) for m in methods]}

    @staticmethod
    def _result(collection, method, source, ranking, gold, k, **extra):
        """Common output of a method. ranking: list of (document ID, score) in rank order."""
        return {"id": method, "name": METHODS[method][0], "source": source, "ms": None, "warning": None,
                "query_used": None, "dataset_mrr": round(collection.mrr[method], 2),
                "gold_rank": next((i for i, (doc_id, _) in enumerate(ranking, 1) if doc_id in gold), None),
                "documents": [{"rank": i, "doc_id": doc_id, "score": score, "relevant": doc_id in gold, "best_unit": None,
                               "text": collection.texts[collection.position[doc_id]]}
                              for i, (doc_id, score) in enumerate(ranking[:k], 1)], **extra}

    def _live(self, collection, query, vector, encode_ms, gold, method, k):
        source = TEXT["source_live"]
        if method in UNIT_FOLDERS and method not in collection.units:
            return self._result(collection, method, source, [], gold, k,
                                warning=TEXT["missing_units"].format(folder=UNIT_FOLDERS[method]))
        start, warning, unit_scores = time.perf_counter(), None, None
        if method != "e5":
            lexical = collection.bm25.scores(core.tokenize(query))
            if not lexical.any():
                warning = TEXT["no_known_word"]
        if method != "bm25":
            dense = collection.doc_vectors @ vector
        if method in UNIT_FOLDERS:
            pooled, unit_scores = collection.units[method].pool(vector)
            dense = core.fuse_representations(dense, pooled)
        scores = lexical if method == "bm25" else dense if method == "e5" else core.fuse_lexical(dense, lexical)
        order = core.top_documents(scores)
        ms = 1000 * (time.perf_counter() - start) + (encode_ms if method != "bm25" else 0)
        result = self._result(collection, method, source, [(collection.doc_ids[i], float(scores[i])) for i in order],
                              gold, k, ms=round(ms, 1), warning=warning, query_used=query)
        if unit_scores is not None:
            for document in result["documents"]:
                document["best_unit"] = collection.units[method].best_text(
                    collection.position[document["doc_id"]], unit_scores)
        return result

    def _saved(self, collection, qid, same_text, gold, method, k):
        source = TEXT["source_saved"]
        if qid is None:
            return self._result(collection, method, source, [], gold, k,
                                warning=TEXT["choose_id" if same_text else "saved_only_sample"])
        p = collection.saved[method][qid]
        return self._result(collection, method, source, [(doc_id, None) for doc_id in p["pred"]], gold, k,
                            query_used=p["input"])


def make_handler(service):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, content, content_type="application/json; charset=utf-8"):
            body = content if isinstance(content, bytes) else json.dumps(content, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _run(self, action):
            try:
                self._send(200, action())
            except (InputError, json.JSONDecodeError, UnicodeDecodeError, KeyError, TypeError) as e:
                self._send(400, {"error": str(e) if isinstance(e, InputError) else TEXT["invalid_request"]})

        def do_GET(self):
            url = urlparse(self.path)
            params = {name: values[0] for name, values in parse_qs(url.query).items()}
            if url.path == "/":
                with open(os.path.join(core.HERE, "static", "index.html"), "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            elif url.path == "/api/datasets":
                self._send(200, {"datasets": service.datasets(), "strings": STRINGS["page"], "methods": [
                    {"id": m, "name": name, "live": m in LIVE} for m, (name, _) in METHODS.items()]})
            elif url.path == "/api/samples":
                self._run(lambda: service.samples(params["dataset"], params.get("search", "")))
            else:
                self._send(404, {"error": TEXT["not_found"]})

        def do_POST(self):
            if self.path != "/api/search":
                return self._send(404, {"error": TEXT["not_found"]})
            length = int(self.headers.get("Content-Length") or 0)
            if length > 20000:
                return self._send(413, {"error": TEXT["too_large"]})
            body = self.rfile.read(length)

            def action():
                request = json.loads(body)
                if not isinstance(request, dict):
                    raise InputError(TEXT["not_object"])
                return service.search(request["dataset"], request["query"], request["methods"],
                                      request.get("k", 10), request.get("query_id"))
            self._run(action)

        def log_message(self, *args):
            pass
    return Handler


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8017
    service = SearchService()
    service.encode("warm up")
    print(f"Serving {len(service.datasets())} datasets at http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), make_handler(service)).serve_forever()
