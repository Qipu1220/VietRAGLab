#!/usr/bin/env python3
"""Additional analyses of the saved rankings of the main campaign.

1. Direct comparison of R+E (E5+BM25, original query) with the full configuration: cluster bootstrap, Holm over 10 datasets.
2. Effect of query rewriting with each document representation held fixed (70 pairs).
3. Queries whose rewritten version differs only by expanded abbreviations.
Usage: VIETRAGLAB_EXPORT=<export folder> python3 -I analysis/gen_extra.py   (standard library only)
Captions are Vietnamese because the tables are part of a Vietnamese thesis.
"""
import csv
import difflib
import glob
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stats_utils import DS, OUT, bootstrap, normalize_query, holm, query_clusters, true_minus, write  # noqa: E402,F401

K = os.environ.get("VIETRAGLAB_EXPORT", os.path.join(HERE, "..", "export"))
FULL = "p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25"
BASE = "p1-e5-bm25"
REPS = [("R", "raw"), ("E", "extraction"), ("A", "anchors"), ("R{+}E", "raw-extraction"),
        ("R{+}A", "raw-anchors"), ("E{+}A", "extraction-anchors"), ("R{+}E{+}A", "raw-extraction-anchors")]

rid = {}
for f in glob.glob(os.path.join(K, "runs", "202610*", "run.yaml")):
    r = json.load(open(f, encoding="utf-8"))
    if r["status"] == "final" and "v15-model-output" in r["hyperparams"]["extra"]["source"]:
        rid[r["data"]["dataset"], r["description"].split(" / ")[1]] = r["run_id"]


def cfg(rep, q):
    if rep == "raw":
        return BASE if q == "original" else "p2-e5-raw-reformulated-bm25"
    return f"{'p3' if '-' in rep else 'p2'}-e5-{rep}-{q}-bm25"


def preds(d, c):
    with open(os.path.join(K, "runs", rid[d, c], "pred_eval.jsonl"), encoding="utf-8") as f:
        return {j["id"]: j for j in map(json.loads, f)}


def rank(p):
    g = set(p["gold"])
    return next((i for i, x in enumerate(p["pred"], 1) if x in g), None)


def rr(p):
    r = rank(p)
    return 1 / r if r and r <= 10 else 0.0


check, used = {}, set()
data = {}
for d in DS:
    data[d] = {c: preds(d, c) for c in {BASE, FULL} | {cfg(r, q) for _, r in REPS for q in ("original", "reformulated")}}
    used |= {(d, c) for c in data[d]}

# 1. direct comparison
direct = []
for d in DS:
    a, b = data[d][cfg("raw-extraction", "original")], data[d][FULL]
    g = query_clusters(data[d][BASE])
    direct.append((sum(map(rr, a.values())) / len(a) * 100, sum(map(rr, b.values())) / len(b) * 100,
               *bootstrap({i: rr(b[i]) - rr(a[i]) for i in a}, g)))
    x = data[d][BASE]
    check.setdefault("ci_check", {})[d] = bootstrap({i: rr(b[i]) - rr(x[i]) for i in b}, g)
p_holm = holm([k[5] for k in direct])
rows = []
for d, k, p in zip(DS, direct, p_holm):
    check.setdefault("direct", {})[d] = [*k, p]
    rows.append(f"{d} & {k[0]:.2f} & {k[1]:.2f} & {k[2]:+.2f} [{k[3]:.2f}, {k[4]:.2f}] & {k[5]:.4f} & "
                + (f"\\textbf{{{p:.4f}}}" if p < .05 else f"{p:.4f}") + " \\\\")
write("tab_direct.tex", "So sánh trực tiếp cấu hình đề xuất với E5+BM25 giữ $R{+}E$ và truy vấn gốc (MRR@10, \\%). $\\Delta$: đề xuất trừ $R{+}E$ "
      "(điểm phần trăm), CI biên 95\\% bootstrap theo cụm (10\\,000 lượt); $p_{\\text{Holm}}$ hiệu chỉnh trên mười bộ, in đậm khi dưới 0.05. "
      "Phép so sánh được bổ sung sau khi đã xem kết quả.", "tab:direct", "lccccc",
      "\\textbf{Bộ dữ liệu} & $R{+}E$ & \\textbf{Đề xuất} & $\\Delta$ \\textbf{[CI 95\\%]} & $p$ & $p_{\\text{Holm}}$", rows)

# 2. Q by representation
rows, n_up = [], [0] * len(REPS)
for d in DS:
    v = []
    for j, (_, r) in enumerate(REPS):
        o, q = data[d][cfg(r, "original")], data[d][cfg(r, "reformulated")]
        x = 100 * (sum(map(rr, q.values())) - sum(map(rr, o.values()))) / len(o)
        n_up[j] += x > 1e-9
        v.append(x)
    check.setdefault("q_by_representation", {})[d] = v
    rows.append(d + " & " + " & ".join(f"{x:+.2f}" for x in v) + " \\\\")
rows += ["\\hline", "Số bộ tăng & " + " & ".join(map(str, n_up)) + " \\\\"]
check["q_n_datasets_up"] = n_up
write("tab_q_reps.tex", "Thay đổi MRR@10 (điểm phần trăm) khi bật viết lại truy vấn, giữ cố định E5+BM25 và từng cách biểu diễn tài liệu.",
      "tab:qreps", "l" + "c" * len(REPS), "\\textbf{Bộ dữ liệu} & " + " & ".join(f"${n}$" for n, _ in REPS), rows)

# 3. expanded abbreviations only
ABBREVIATIONS = {"k": "không", "ko": "không", "kh": "không", "hok": "không", "đc": "được", "dc": "được", "sđt": "số điện thoại",
           "sdt": "số điện thoại", "m": "mình", "mk": "mình", "ib": "nhắn tin", "vs": "với", "ntn": "như thế nào",
           "ktra": "kiểm tra", "sp": "sản phẩm", "nv": "nhân viên", "tk": "tài khoản", "đt": "điện thoại",
           "r": "rồi", "bn": "bao nhiêu", "a": "anh", "e": "em", "c": "chị", "tn": "tin nhắn", "j": "gì", "vd": "ví dụ"}


def strip_accents(s):
    s = unicodedata.normalize("NFD", s.casefold().replace("đ", "d"))
    return "".join(c for c in s if not unicodedata.combining(c))


def words(s):
    return re.findall(r"\w+", unicodedata.normalize("NFC", s).casefold())


def find_expansions(a, b):
    """List of (abbreviation, full phrase) pairs if they are the only difference; otherwise None."""
    out = []
    for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if op != "replace" or j - i != 1:
            return None
        t, phrase = a[i], b[k:l]
        is_acronym = len(phrase) >= 2 and "".join(strip_accents(x)[0] for x in phrase) == strip_accents(t)
        if not is_acronym and ABBREVIATIONS.get(t) != " ".join(phrase):
            return None
        out.append((t, " ".join(phrase)))
    return out or None


with open(os.path.join(OUT, "expansion.tsv"), "w", encoding="utf-8") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["dataset", "id", "original", "rewritten", "expansions", "rank_original", "rank_rewritten"])
    expanded = {}
    for d in DS:
        o, q = data[d][BASE], data[d][cfg("raw", "reformulated")]
        dl, single, clusters = {}, set(), query_clusters(o)
        n = [0, 0, 0, 0, 0.0, 0.0]
        for i in o:
            g = find_expansions(words(o[i]["input"]), words(q[i]["input"]))
            if g:
                x, y = rr(o[i]), rr(q[i])
                dl[i] = y - x
                if len(g) == 1:
                    single.add(i)
                n[0] += 1; n[1] += y > x; n[2] += y < x; n[3] += y == x; n[4] += x; n[5] += y
                w.writerow([d, i, o[i]["input"], q[i]["input"], "; ".join(f"{s}={t}" for s, t in g), rank(o[i]), rank(q[i])])
        expanded[d] = (dl, [y for y in ([i for i in x if i in dl] for x in clusters) if y], n, single)
        unchanged = sum(words(o[i]["input"]) == words(q[i]["input"]) for i in o)
        check.setdefault("expansion", {})[d] = dict(n=n[0], up=n[1], down=n[2], same=n[3], mrr_original=100 * n[4] / n[0] if n[0] else None,
                                                  mrr_rewritten=100 * n[5] / n[0] if n[0] else None, unchanged=unchanged)
rows = []
others = [d for d in DS if d not in ("CSConDa", "ViRHE4QA") and expanded[d][0]]
for name, group in [("CSConDa", ["CSConDa"]), ("ViRHE4QA", ["ViRHE4QA"]), (f"{len(others)} bộ khác", others), ("Tổng", DS)]:
    dl = {(d, i): v for d in group for i, v in expanded[d][0].items()}
    g = [[(d, i) for i in x] for d in group for x in expanded[d][1]]
    n = [sum(expanded[d][2][k] for d in group) for k in range(6)]
    t = bootstrap(dl, g)
    check.setdefault("expansion_ci", {})[name] = [*n, len(g), *t]
    # sensitivity: keep only queries with exactly one replacement
    dl1 = {k: v for k, v in dl.items() if k[1] in expanded[k[0]][3]}
    g1 = [y for y in ([k for k in x if k in dl1] for x in g) if y]
    t1 = bootstrap(dl1, g1)
    check.setdefault("expansion_single", {})[name] = [len(dl1), len(g1), *t1]
    if name == "Tổng":
        rows.append("\\hline")
    ci = f"{t[0]:+.2f} [{t[1]:.2f}, {t[2]:.2f}]" if n[0] >= 30 else f"{t[0]:+.2f}"
    ci1 = f"{t1[0]:+.2f} [{t1[1]:.2f}, {t1[2]:.2f}]" if len(dl1) >= 30 else f"{t1[0]:+.2f}"
    rows.append(f"{name} & {n[0]} & {n[1]} & {n[2]} & {n[3]} & {100*n[4]/n[0]:.2f} & {100*n[5]/n[0]:.2f} & {ci} & {len(dl1)} & {ci1} \\\\")
write("tab_expansion.tex", "Ảnh hưởng của các phép thay viết tắt trên những truy vấn mà bản viết lại chỉ khác ở một hoặc nhiều phép thay này (E5+BM25, văn bản gốc; MRR@10, \\%). "
      "Tăng, giảm, giữ: số truy vấn theo RR@10. $\\Delta$: điểm phần trăm, CI 95\\% bootstrap theo cụm, chỉ tính khi có ít nhất 30 truy vấn. "
      "Hai cột cuối chỉ giữ truy vấn có đúng một phép thay.",
      "tab:expansion", "lrrrrccc|rc", "\\textbf{Bộ dữ liệu} & $n$ & \\textbf{Tăng} & \\textbf{Giảm} & \\textbf{Giữ} & \\textbf{Gốc} & "
      "\\textbf{Giải nghĩa} & $\\Delta$ \\textbf{[CI 95\\%]} & $n_1$ & $\\Delta_1$ \\textbf{[CI 95\\%]}", rows)
with open(os.path.join(OUT, "check_extra.json"), "w", encoding="utf-8") as f:
    json.dump(check, f, ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "used_runs_extra.tsv"), "w", encoding="utf-8") as f:
    for d, c in sorted(used):
        f.write(f"orig / {d} / {c}\t{rid[d, c]}\n")
for k, v in check.items():
    print(k, json.dumps(v, ensure_ascii=False))
