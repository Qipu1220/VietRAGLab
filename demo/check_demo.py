"""Test the demo through its API and compare it with the saved results of the main campaign.

Usage: uv run python check_demo.py            full: 9041 queries on every live method (a few minutes)
       uv run python check_demo.py --quick    functional tests only, writes no result file
Needs cache/ for all ten datasets. Starts its own server on a free port. Exits with 1 if a test fails.
Output: results_check.json
"""
import json
import os
import platform
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import core
import server

# Extractions are not released; without them the R+E tests are skipped.
HAS_EXTRACTIONS = all(core.Units.available(d) for d in core.DATASETS)
# live methods with saved rankings to compare with
METHODS = [m for m, (_, config) in server.LIVE.items() if config and (HAS_EXTRACTIONS or m != "re")]
MRR_TOLERANCE = 0.05  # percentage points
CHECKS = []


def check(name, passed, detail=""):
    CHECKS.append({"name": name, "passed": bool(passed), "detail": detail})
    print("PASS" if passed else "FAIL", name, detail, flush=True)


def call(port, body):
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    request = urllib.request.Request(f"http://127.0.0.1:{port}/api/search", data)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.load(response), 1000 * (time.perf_counter() - start)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e), 1000 * (time.perf_counter() - start)


def compare_saved(port, service):
    """Send every evaluation query through the API and compare with the predictions of the main campaign."""
    out = {}
    for dataset in core.DATASETS:
        collection = service.collection(dataset)
        saved = {m: core.load_predictions(service.runs[dataset, server.LIVE[m][1]]) for m in METHODS}
        totals = {m: dict(top1=0, top10=0, overlap10=0, mrr=0.0, saved_mrr=0.0) for m in METHODS}
        for qid, query in collection.queries.items():
            status, response, _ = call(port, {"dataset": dataset, "query": query["input"], "query_id": qid,
                                              "methods": METHODS})
            if status != 200 or response["query_id"] != qid:
                raise SystemExit(f"{dataset}/{qid}: the API returned {status}, {response.get('error')}")
            for result in response["results"]:
                ranking = [d["doc_id"] for d in result["documents"]]
                p, total = saved[result["id"]][qid], totals[result["id"]]
                total["top1"] += ranking[0] == p["pred"][0]
                total["top10"] += ranking == p["pred"][:10]
                total["overlap10"] += len(set(ranking) & set(p["pred"][:10])) / 10
                total["mrr"] += core.rr10(ranking, p["gold"])
                total["saved_mrr"] += core.rr10(p["pred"], p["gold"])
        n = len(collection.queries)
        out[dataset] = {"n": n, "n_documents": len(collection.doc_ids),
                        "n_extractions": len(collection.units["re"].texts) if HAS_EXTRACTIONS else None,
                        **{m: {key: 100 * value / n for key, value in total.items()} for m, total in totals.items()}}
        gap = max(abs(out[dataset][m]["mrr"] - out[dataset][m]["saved_mrr"]) for m in METHODS)
        check(f"compare {dataset}", gap <= MRR_TOLERANCE, f"{n} queries, largest MRR@10 difference {gap:.3f} points")
    return out


def compare_chunks(port, service):
    """R+C is not part of the main campaign: compare its MRR@10 with results_supplementary.json."""
    with open(os.path.join(core.HERE, "results_supplementary.json"), encoding="utf-8") as f:
        supplementary = json.load(f)
    out = {}
    for dataset in core.DATASETS:
        queries, saved = service.collection(dataset).queries, supplementary[dataset]["sets"]["main"]
        total = 0.0
        for qid, query in queries.items():
            _, response, _ = call(port, {"dataset": dataset, "query": query["input"], "query_id": qid, "methods": ["rc"]})
            total += core.rr10([d["doc_id"] for d in response["results"][0]["documents"]], query["gold"])
        out[dataset] = {"mrr": 100 * total / len(queries), "saved_mrr": 100 * sum(r["RC"] for r in saved) / len(saved)}
    gap = max(abs(v["mrr"] - v["saved_mrr"]) for v in out.values())
    check("compare R+C with results_supplementary.json", gap <= MRR_TOLERANCE,
          f"largest MRR@10 difference {gap:.3f} points")
    return out


def functional_tests(port, service):
    """Functions F1-F3, queries with identical text, and unexpected input."""
    new_query = "cách đổi mật khẩu"  # "how to change the password"
    query = service.collection("CSConDa").queries["1595"]["input"]
    _, response, _ = call(port, {"dataset": "CSConDa", "query": query,
                                 "methods": ["e5-bm25"] + ["re"] * HAS_EXTRACTIONS + ["saved-full"]})
    example = [{"name": r["name"], "source": r["source"], "top3": [d["doc_id"] for d in r["documents"][:3]],
                "gold_rank": r["gold_rank"]} for r in response["results"]]
    check("F1-F3: query 1595", [r["gold_rank"] for r in example] == [9] + [1] * (len(example) - 1)
          and example[0]["top3"] == ["doc-005140", "doc-003480", "doc-003418"]
          and all(r["top3"] == ["doc-001595", "doc-003480", "doc-008090"] for r in example[1:]),
          "rank of the relevant document: " + ", ".join(str(r["gold_rank"]) for r in example))
    status, response, _ = call(port, {"dataset": "CSConDa", "query": new_query, "methods": METHODS})
    check(f"new query: {len(METHODS)} live methods", status == 200 and response["query_id"] is None
          and all(len(r["documents"]) == 10 and r["ms"] is not None for r in response["results"])
          and (not HAS_EXTRACTIONS or all(d["best_unit"] for d in response["results"][3]["documents"])))
    status, response, _ = call(port, {"dataset": "CSConDa", "query": new_query, "methods": ["rc"]})
    documents = response["results"][0]["documents"]
    check("new query: R+C", status == 200 and len(documents) == 10
          and all(d["best_unit"] and d["best_unit"].split()[0] in d["text"] for d in documents))

    # Every ID in a group with identical text must get its own relevant documents and saved rank.
    groups = errors = n_ids = 0
    for dataset in core.DATASETS:
        collection = service.collection(dataset)
        for text, ids in collection.ids_by_text.items():
            if collection.resolve_id(text, None)[0] is not None:
                continue
            groups, n_ids = groups + 1, n_ids + len(ids)
            status, response, _ = call(port, {"dataset": dataset, "query": text, "methods": ["bm25", "saved-full"]})
            errors += not (status == 200 and response["query_id"] is None and not response["gold"]
                           and [x["id"] for x in response["same_text_ids"]] == ids
                           and not response["results"][1]["documents"])
            for qid in ids:
                status, response, _ = call(port, {"dataset": dataset, "query": text, "query_id": qid,
                                                  "methods": ["saved-full"]})
                p = collection.saved["saved-full"][qid]
                rank = next((i for i, x in enumerate(p["pred"], 1) if x in p["gold"]), None)
                errors += not (status == 200 and response["gold"] == p["gold"]
                               and response["results"][0]["gold_rank"] == rank)
    check("identical text, different relevant documents", groups > 0 and errors == 0,
          f"{groups} groups, {n_ids} IDs, {errors} errors")

    base = {"dataset": "CSConDa", "query": new_query, "methods": ["bm25"]}
    invalid = {
        "empty query": {**base, "query": "   "}, "more than 2000 characters": {**base, "query": "a" * 2001},
        "query is not a string": {**base, "query": 5}, "unknown dataset": {**base, "dataset": "../x"},
        "wrong dataset type": {**base, "dataset": ["CSConDa"]},
        "unknown method": {**base, "methods": ["x"]}, "wrong method type": {**base, "methods": [["bm25"]]},
        "no method": {**base, "methods": []}, "missing fields": {"dataset": "CSConDa"},
        "k is not a number": {**base, "k": "abc"}, "k out of range": {**base, "k": 0},
        "ID does not match the query": {**base, "query_id": "1595"}, "wrong ID type": {**base, "query_id": 1595},
        "malformed JSON": b"{", "not an object": [1], "not UTF-8": b"\xff\xfe{",
    }
    rejected = {}
    for name, body in invalid.items():
        status, response, _ = call(port, body)
        rejected[name] = [status, response.get("error")]
        check("reject: " + name, status == 400 and response.get("error"), f"{status} {response.get('error')}")
    status, response, _ = call(port, {**base, "query": "🙂 ???", "methods": ["bm25", "rc"]})
    check("symbols only", status == 200 and all(r["warning"] and r["documents"] for r in response["results"]),
          response["results"][0]["warning"])
    status, response, _ = call(port, {**base, "methods": ["rc", "saved-full"]})
    check("new query, saved configuration", status == 200 and response["results"][0]["documents"]
          and not response["results"][1]["documents"] and response["results"][1]["warning"],
          response["results"][1]["warning"])
    # "beef pho recipe" on a legal corpus
    status, response, _ = call(port, {"dataset": "ALQAC", "query": "công thức nấu phở bò", "methods": ["rc"]})
    check("out of scope (known limitation: still returns a list)",
          status == 200 and len(response["results"][0]["documents"]) == 10)
    return example, rejected


def response_times(port, service):
    """End-to-end time through the API: first 100 queries of each dataset, sequential, corpus already loaded."""
    out = {}
    for dataset in core.DATASETS:
        out[dataset] = {}
        for method in [m for m in ("e5-bm25", "re") if m in METHODS]:
            timings = sorted(call(port, {"dataset": dataset, "query": p["input"], "query_id": qid, "methods": [method]})[2]
                             for qid, p in list(service.collection(dataset).queries.items())[:100])
            out[dataset][method] = {"median": statistics.median(timings), "p95": timings[94]}
    return out


def main():
    quick = "--quick" in sys.argv[1:]
    service = server.SearchService()
    service.encode("warm up")
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(service))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    port = httpd.server_address[1]
    out = {"environment": {"platform": platform.platform(), "cpu": platform.machine(),
                           "python": platform.python_version(), "e5_device": str(service.model.device)}}
    out["query_1595"], out["rejected"] = functional_tests(port, service)
    if not quick:
        out["response_ms"] = response_times(port, service)
        out["comparison"] = compare_saved(port, service)
        out["comparison_chunks"] = compare_chunks(port, service)
    httpd.shutdown()
    failed = [c["name"] for c in CHECKS if not c["passed"]]
    print(f"\n{len(CHECKS) - len(failed)}/{len(CHECKS)} tests passed.")
    if not quick:
        out["checks"] = CHECKS
        with open(os.path.join(core.HERE, "results_check.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
