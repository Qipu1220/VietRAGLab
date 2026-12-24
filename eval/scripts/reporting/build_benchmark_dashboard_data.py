"""Build dashboard data for the accented/unaccented benchmark artifact.

Inputs (repo-relative):
  eval/reports/pyvi-full-benchmark-2026-11-24/report.json   (4,231 paired cases)
  eval/plans/educoqa-titlectx-2026-11-26/comparison.json    (EduCoQA title-context)
Outputs: JSON files {rows, meta} in the directory given as argv[1].

Selection, per dataset and per query mode (accented / unaccented):
  baseline = Plan 1 ("paper" plan) method with the highest MRR@10 in that mode;
  fixed    = p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25 (R+E+A;
             primary since the user decision of 2026-11-26, post-hoc; E+A was the
             earlier primary and is kept as the "ea" comparison row);
  best     = any method with the highest MRR@10 in that mode (test-selected).
All five metrics of a role come from that one method. Values are percent.
"""
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
REPORT = Path("eval/reports/pyvi-full-benchmark-2026-11-24/report.json")
TITLECTX = Path("eval/plans/educoqa-titlectx-2026-11-26/comparison.json")
FIXED = "p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25"
OLD_PRIMARY = "p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25"
METRICS = ["P@1", "R@10", "MRR@10", "nDCG@10", "R@20"]
HARD = ["CSConDa", "EduCoQA", "VlogQA", "ViRe4MRC"]
CODE = Path(__file__).read_text(encoding="utf-8")

report = json.loads(REPORT.read_text(encoding="utf-8"))
r2 = lambda v: round(float(v), 2)


def pick(rows, mode, plan=None):
    pool = [x for x in rows if plan is None or x["plan"] == plan]
    return max(pool, key=lambda x: (x[mode]["MRR@10"], x["method"] == FIXED))


wide, roles = [], []
for ds in report["datasets"]:
    rows = [x for x in report["rows"] if x["dataset"] == ds]
    fixed = next(x for x in rows if x["method"] == FIXED)
    chosen = {}
    for mode, short in (("accented", "acc"), ("unaccented", "unacc")):
        chosen[short] = {"base": pick(rows, mode, "paper"), "fixed": fixed, "best": pick(rows, mode)}
        for role, row in chosen[short].items():
            roles.append({"key": f"{ds}|{short}|{role}", "dataset": ds, "query": short, "role": role,
                          "method": row["method"]})
    for m in METRICS:
        rec = {"key": f"{ds}|{m}", "dataset": ds, "group": "hard" if ds in HARD else "easy", "metric": m}
        for short, mode in (("acc", "accented"), ("unacc", "unaccented")):
            for role in ("base", "fixed", "best"):
                rec[f"{role}_{short}"] = r2(chosen[short][role][mode][m])
            rec[f"d_fixed_{short}"] = r2(rec[f"fixed_{short}"] - rec[f"base_{short}"])
            rec[f"d_best_{short}"] = r2(rec[f"best_{short}"] - rec[f"base_{short}"])
        rec["drop_base"] = r2(rec["base_unacc"] - rec["base_acc"])
        rec["drop_fixed"] = r2(rec["fixed_unacc"] - rec["fixed_acc"])
        wide.append(rec)

summary = []
for m in METRICS:
    sel = [w for w in wide if w["metric"] == m]
    summary.append({"metric": m, "datasets": len(sel),
                    "fixed_wins_acc": sum(w["d_fixed_acc"] > 0 for w in sel),
                    "fixed_wins_unacc": sum(w["d_fixed_unacc"] > 0 for w in sel),
                    "fixed_gain_min_unacc": min(w["d_fixed_unacc"] for w in sel),
                    "fixed_gain_max_unacc": max(w["d_fixed_unacc"] for w in sel),
                    "fixed_gain_min_acc": min(w["d_fixed_acc"] for w in sel),
                    "fixed_gain_max_acc": max(w["d_fixed_acc"] for w in sel)})

# Shared configurations: one method for all 10 datasets, judged against two
# baseline definitions. "strongest" = best Plan 1 method by MRR@10 in the same
# query mode (as above); "report" = the PyVi report's baseline, i.e. the best
# Plan 1 method by *unaccented* MRR@10, applied to both modes.
CONFIGS = [
    ("fixed", "Hệ thống cố định (4 model, R+E+A)", FIXED),
    ("shared_best", "Tốt nhất dùng chung (E5+OpenAI+AITeamVN, R+E)", "p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25"),
    ("no_loss", "Không thua lần nào (E5+AITeamVN+Jina, R+E)", "p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25"),
    ("ea", "4 model, E+A (cố định cũ)", OLD_PRIMARY),
]
configs = []
for cid, clabel, method in CONFIGS:
    for short, mode in (("acc", "accented"), ("unacc", "unaccented")):
        wins_strong = wins_report = 0
        worst = (None, None)
        for ds, info in report["datasets"].items():
            rows = {x["method"]: x for x in report["rows"] if x["dataset"] == ds}
            value = rows[method][mode]["MRR@10"]
            strongest = pick(list(rows.values()), mode, "paper")[mode]["MRR@10"]
            report_base = rows[info["baseline"][0]][mode]["MRR@10"]
            wins_strong += value > strongest
            wins_report += value > report_base
            delta = value - strongest
            if worst[0] is None or delta < worst[0]:
                worst = (delta, ds)
        configs.append({"key": f"{cid}|{short}", "config": clabel, "method": method, "query": short,
                        "wins_strong": wins_strong, "wins_report": wins_report, "datasets": len(report["datasets"]),
                        "worst_delta": r2(worst[0]), "worst_dataset": worst[1]})

# Experiment status, from the completion records listed in `evidence`.
v15 = json.loads(Path("eval/reports/campaign-metrics-2026-10-28-v15-complete/snapshot.json").read_text(encoding="utf-8"))
done = report["completion"]
status = [
    {"key": "s1", "area": "Đã chạy", "item": "Campaign query có dấu (v15)", "state": "done",
     "done": v15["reported_successes"], "total": v15["target"], "date": v15["finished_at"][:10],
     "note": "10 dataset, 422–424 phương pháp mỗi dataset, mẫu q1000 seed 42.",
     "evidence": "eval/reports/campaign-metrics-2026-10-28-v15-complete/snapshot.json"},
    {"key": "s2", "area": "Đã chạy", "item": "Campaign query không dấu (PyVi)", "state": "done",
     "done": done["unique_quality_cases"], "total": done["unique_quality_cases"], "date": done["completed_at"][:10],
     "note": f"Ghép cặp với campaign có dấu: {done['preserved_cases']} lượt giữ lại, {done['new_cases']} lượt mới. UIT-ViQuAD có 1 câu rewrite được khôi phục (đã khai báo).",
     "evidence": "eval/reports/pyvi-full-benchmark-2026-11-24/report.json"},
    {"key": "s3", "area": "Đã chạy", "item": "EduCoQA ghép tiêu đề vào extraction và anchors", "state": "done",
     "done": 4, "total": 4, "date": "2026-11-26",
     "note": "Có dấu và không dấu × {E+A, R+E+A}. Thử nghiệm sau khi xem kết quả, không thay hệ thống chính. Không gọi LLM; chỉ embed lại bằng 4 model.",
     "evidence": "eval/plans/educoqa-titlectx-2026-11-26/RESULTS.md"},
    {"key": "s4", "area": "Phát hiện", "item": "Extraction/anchors v8 của EduCoQA mất chủ thể", "state": "found",
     "done": None, "total": None, "date": "2026-11-26",
     "note": "Trường context rỗng ở 100% unit và anchor; 404/2.002 anchor trùng nhau. Đã sửa trong bản thử nghiệm ghép tiêu đề.",
     "evidence": ".memory/knowledge/pitfalls.md"},
    {"key": "s5", "area": "Phát hiện", "item": "Hệ thống cố định thua baseline mạnh nhất khi có dấu", "state": "found",
     "done": None, "total": None, "date": "2026-11-26",
     "note": "Cố định R+E+A thua baseline Plan 1 mạnh nhất ở 2/10 dataset khi có dấu (MRR@10: EduCoQA −1,63; ViMedAQA −0,37); thắng 10/10 khi không dấu. Cố định cũ E+A thua 5/10.",
     "evidence": "bảng Cấu hình dùng chung"},
    {"key": "s6", "area": "Chưa làm", "item": "Kiểm tra lỗi context rỗng trên 9 dataset còn lại", "state": "todo",
     "done": None, "total": None, "date": None,
     "note": "Prompt transformation dặn để context rỗng, nên có thể ảnh hưởng mọi dataset. Không tốn API.", "evidence": ""},
    {"key": "s7", "area": "Chưa làm", "item": "Chọn cấu hình dùng chung trên dữ liệu tách riêng", "state": "todo",
     "done": None, "total": None, "date": None,
     "note": "Ví dụ chọn trên 9 dataset, đánh giá trên dataset còn lại, để có con số không bị chọn theo tập test.", "evidence": ""},
    {"key": "s8", "area": "Chưa làm", "item": "Tiêu đề tốt hơn cho EduCoQA", "state": "todo",
     "done": None, "total": None, "date": None,
     "note": "Hiện chỉ có 171 tiêu đề khác nhau cho 260 tài liệu.", "evidence": ""},
    {"key": "s9", "area": "Chưa xác minh", "item": "Mẫu q1000 có trùng mẫu của paper không", "state": "unverified",
     "done": None, "total": None, "date": None,
     "note": "paper_sample_identity_verified = false; số của paper chỉ để tham chiếu.", "evidence": "eval/reports/pyvi-full-benchmark-2026-11-24/report.json"},
]

# Paper-style table: every local Plan 1 row (same inputs as ours) plus our
# configurations, per dataset and query mode, with Δ MRR@10 = ours − row.
MODEL_NAME = {"openai": "text-embedding-3-large", "aiteamvn": "AITeamVN/Vietnamese_Embedding_v2",
              "e5": "intfloat/multilingual-e5-large", "jina": "jinaai/jina-embeddings-v3", "bge-m3": "BAAI/bge-m3",
              "embeddinggemma": "google/EmbeddingGemma-300m", "snowflake": "Snowflake/snowflake-arctic-embed-l-v2.0"}
MODEL_ORDER = ["openai", "aiteamvn", "e5", "jina", "bge-m3", "snowflake", "embeddinggemma"]
VARIANT_ORDER = ["Dense", "+ BM25 (α)", "+ TF-IDF (α)", "+ BM25 (RRF)"]
OURS = [("fixed", "Cố định: 4 model, R+E+A", FIXED),
        ("ea", "4 model, E+A (cố định cũ)", OLD_PRIMARY),
        ("shared", "E5 + OpenAI + AITeamVN, R+E", "p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25"),
        ("noloss", "E5 + AITeamVN + Jina, R+E", "p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25")]
M_FIELDS = {"P@1": "p1", "R@10": "r10", "MRR@10": "mrr10", "nDCG@10": "ndcg10", "R@20": "r20"}


def variant(spec):
    if not spec["models"]:
        return "TF-IDF" if spec["lexical"] == "tfidf" else "BM25"
    if not spec["lexical"]:
        return "Dense"
    return f"+ {'BM25' if spec['lexical'] == 'bm25' else 'TF-IDF'} ({'RRF' if spec['fusion'] == 'rrf' else 'α'})"


SHORT_MODEL = {"e5": "E5", "openai": "OpenAI", "aiteamvn": "AITeamVN", "jina": "Jina"}
SHORT_REP = {"raw": "R", "extraction": "E", "anchors": "A"}


def describe(spec):
    """Readable composition of a method: models · views · query · lexical."""
    models = " + ".join(SHORT_MODEL.get(m, m) for m in spec["models"]) or "—"
    views = "+".join(SHORT_REP.get(v, v) for v in spec["representations"])
    query = "rewrite" if spec["query_mode"] == "reformulated" else "query gốc"
    lexical = {None: "chỉ dense", "bm25": "+ BM25", "tfidf": "+ TF-IDF"}.get(spec["lexical"], spec["lexical"])
    return f"{models} · {views} · {query} · {lexical}"


paper = []
for ds in report["datasets"]:
    rows = {x["method"]: x for x in report["rows"] if x["dataset"] == ds}
    for short, mode in (("acc", "accented"), ("unacc", "unaccented")):
        ours = {cid: rows[m][mode] for cid, _, m in OURS}
        best = pick(list(rows.values()), mode)
        ours["best"] = best[mode]
        entries = []
        for m, x in rows.items():
            if x["plan"] != "paper":
                continue
            spec = x["spec"]
            model = spec["models"][0] if spec["models"] else ""
            v = variant(spec)
            order = (0, 0, 0) if not model else (1, MODEL_ORDER.index(model) if model in MODEL_ORDER else 99,
                                                  VARIANT_ORDER.index(v) if v in VARIANT_ORDER else 9)
            entries.append((order, "base", MODEL_NAME.get(model, model), v, m, x[mode]))
        for i, (cid, label, m) in enumerate(OURS):
            entries.append(((2, i, 0), "ours", label, describe(rows[m]["spec"]), m, ours[cid]))
        entries.append(((2, 9, 0), "ours", "Tốt nhất ở dataset này", describe(best["spec"]), best["method"], best[mode]))
        for n, (order, grp, model, v, m, vals) in enumerate(sorted(entries)):
            rec = {"key": f"{ds}|{short}|{m}|{grp}", "dataset": ds, "query": short, "group": grp, "order": n,
                   "model": model, "variant": v, "method": m}
            rec.update({f: r2(vals[k]) for k, f in M_FIELDS.items()})
            for cid in ("fixed", "ea", "shared", "noloss", "best"):
                rec[f"d_{cid}"] = r2(ours[cid]["MRR@10"] - vals["MRR@10"])
            paper.append(rec)

# Per-dataset best (non-Plan-1, by MRR@10) vs strongest Plan 1, paired bootstrap
# 10k / seed 42, computed by eval/reports/benchmark-dashboard-2026-11-26/best_vs_base.py
# from the per-query rankings of the PyVi benchmark attempts.
BEST_VS_BASE = Path("eval/reports/benchmark-dashboard-2026-11-26/best_vs_base.json")
spec_of = {x["method"]: x["spec"] for x in report["rows"]}
sig = []
for item in json.loads(BEST_VS_BASE.read_text(encoding="utf-8")):
    short = "acc" if item["mode"] == "accented" else "unacc"
    rec = {"key": f"{short}|{item['dataset']}", "query": short, "dataset": item["dataset"],
           "best": item["best"], "best_desc": describe(spec_of[item["best"]]),
           "base": item["base"], "base_desc": describe(spec_of[item["base"]])}
    for m, f in M_FIELDS.items():
        v = item["metrics"][m]
        rec[f"d_{f}"], rec[f"lo_{f}"], rec[f"hi_{f}"] = r2(v["delta"]), r2(v["ci"][0]), r2(v["ci"][1])
        rec[f"sig_{f}"] = "yes" if v["ci"][0] > 0 or v["ci"][1] < 0 else "no"
    sig.append(rec)

comparison = json.loads(TITLECTX.read_text(encoding="utf-8"))
label = {OLD_PRIMARY: "E+A + BM25 (cố định cũ)",
         FIXED: "R+E+A + BM25 (cố định)"}
titlectx = []
for mode, methods in comparison["groups"].items():
    short = "acc" if mode == "accented" else "unacc"
    for method, value in methods.items():
        for m in METRICS:
            v = value["metrics"][m]
            titlectx.append({"key": f"{short}|{method}|{m}", "query": short, "method": label.get(method, method),
                             "metric": m, "v8": r2(v["v8"] * 100), "titlectx": r2(v["titlectx"] * 100),
                             "delta": r2(v["delta"] * 100), "ci_lo": r2(v["ci95"][0] * 100),
                             "ci_hi": r2(v["ci95"][1] * 100), "p": v["p_two_sided"],
                             "significant": "yes" if v["ci95"][0] > 0 or v["ci95"][1] < 0 else "no"})

meta = [{"label": "build_benchmark_dashboard_data.py", "value": CODE, "type": "code", "lang": "python"},
        {"label": "Input", "value": f"{REPORT} ; {TITLECTX}"}]
for name, rows in (("wide", wide), ("roles", roles), ("summary", summary), ("titlectx", titlectx), ("configs", configs), ("status", status), ("paper", paper), ("sig", sig)):
    (OUT / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta}, ensure_ascii=False), encoding="utf-8")
    print(name, len(rows))
