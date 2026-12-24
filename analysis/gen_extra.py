#!/usr/bin/env python3
"""Phân tích bổ sung từ thứ hạng đã lưu của đợt chính (Tables/used_runs.tsv).

1. So trực tiếp R+E (E5+BM25, truy vấn gốc) với cấu hình đầy đủ: bootstrap theo cụm, Holm trên 10 bộ.
2. Tác động của viết lại khi giữ cố định từng cách biểu diễn tài liệu (70 cặp).
3. Truy vấn mà bản viết lại chỉ khác ở chỗ giải nghĩa từ viết tắt.
Chạy: python3 -I analysis/gen_extra.py   (chỉ dùng thư viện chuẩn)
"""
import collections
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
from thong_ke import DS, OUT, bootstrap, chuan, holm, nhom, tru, write  # noqa: E402,F401

K = os.environ.get("VIETRAGLAB_EXPORT", os.path.join(HERE, "..", "ThongTinKLTN", "KetQua"))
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


check, dung = {}, set()
data = {}
for d in DS:
    data[d] = {c: preds(d, c) for c in {BASE, FULL} | {cfg(r, q) for _, r in REPS for q in ("original", "reformulated")}}
    dung |= {(d, c) for c in data[d]}

# 1. so trực tiếp
kq = []
for d in DS:
    a, b = data[d][cfg("raw-extraction", "original")], data[d][FULL]
    g = nhom(data[d][BASE])
    kq.append((sum(map(rr, a.values())) / len(a) * 100, sum(map(rr, b.values())) / len(b) * 100,
               *bootstrap({i: rr(b[i]) - rr(a[i]) for i in a}, g)))
    x = data[d][BASE]
    check.setdefault("kiem_tra_ci", {})[d] = bootstrap({i: rr(b[i]) - rr(x[i]) for i in b}, g)
ph = holm([k[5] for k in kq])
rows = []
for d, k, p in zip(DS, kq, ph):
    check.setdefault("truc_tiep", {})[d] = [*k, p]
    rows.append(f"{d} & {k[0]:.2f} & {k[1]:.2f} & {k[2]:+.2f} [{k[3]:.2f}, {k[4]:.2f}] & {k[5]:.4f} & "
                + (f"\\textbf{{{p:.4f}}}" if p < .05 else f"{p:.4f}") + " \\\\")
write("tab_direct.tex", "So sánh trực tiếp cấu hình đề xuất với E5+BM25 giữ $R{+}E$ và truy vấn gốc (MRR@10, \\%). $\\Delta$: đề xuất trừ $R{+}E$ "
      "(điểm phần trăm), CI biên 95\\% bootstrap theo cụm (10\\,000 lượt); $p_{\\text{Holm}}$ hiệu chỉnh trên mười bộ, in đậm khi dưới 0.05. "
      "Phép so sánh được bổ sung sau khi đã xem kết quả.", "tab:direct", "lccccc",
      "\\textbf{Bộ dữ liệu} & $R{+}E$ & \\textbf{Đề xuất} & $\\Delta$ \\textbf{[CI 95\\%]} & $p$ & $p_{\\text{Holm}}$", rows)

# 2. Q theo biểu diễn
rows, dem = [], [0] * len(REPS)
for d in DS:
    v = []
    for j, (_, r) in enumerate(REPS):
        o, q = data[d][cfg(r, "original")], data[d][cfg(r, "reformulated")]
        x = 100 * (sum(map(rr, q.values())) - sum(map(rr, o.values()))) / len(o)
        dem[j] += x > 1e-9
        v.append(x)
    check.setdefault("q_bieu_dien", {})[d] = v
    rows.append(d + " & " + " & ".join(f"{x:+.2f}" for x in v) + " \\\\")
rows += ["\\hline", "Số bộ tăng & " + " & ".join(map(str, dem)) + " \\\\"]
check["q_so_bo_tang"] = dem
write("tab_q_reps.tex", "Thay đổi MRR@10 (điểm phần trăm) khi bật viết lại truy vấn, giữ cố định E5+BM25 và từng cách biểu diễn tài liệu.",
      "tab:qreps", "l" + "c" * len(REPS), "\\textbf{Bộ dữ liệu} & " + " & ".join(f"${n}$" for n, _ in REPS), rows)

# 3. chỉ giải nghĩa viết tắt
TU_DIEN = {"k": "không", "ko": "không", "kh": "không", "hok": "không", "đc": "được", "dc": "được", "sđt": "số điện thoại",
           "sdt": "số điện thoại", "m": "mình", "mk": "mình", "ib": "nhắn tin", "vs": "với", "ntn": "như thế nào",
           "ktra": "kiểm tra", "sp": "sản phẩm", "nv": "nhân viên", "tk": "tài khoản", "đt": "điện thoại",
           "r": "rồi", "bn": "bao nhiêu", "a": "anh", "e": "em", "c": "chị", "tn": "tin nhắn", "j": "gì", "vd": "ví dụ"}


def bo_dau(s):
    s = unicodedata.normalize("NFD", s.casefold().replace("đ", "d"))
    return "".join(c for c in s if not unicodedata.combining(c))


def tach(s):
    return re.findall(r"\w+", unicodedata.normalize("NFC", s).casefold())


def giai_nghia(a, b):
    """Danh sách cặp (viết tắt, cụm đầy đủ) nếu đó là khác biệt duy nhất; ngược lại None."""
    out = []
    for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if op != "replace" or j - i != 1:
            return None
        t, cum = a[i], b[k:l]
        chu_dau = len(cum) >= 2 and "".join(bo_dau(x)[0] for x in cum) == bo_dau(t)
        if not chu_dau and TU_DIEN.get(t) != " ".join(cum):
            return None
        out.append((t, " ".join(cum)))
    return out or None


with open(os.path.join(OUT, "expansion.tsv"), "w", encoding="utf-8") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["bo", "id", "goc", "viet_lai", "giai_nghia", "hang_goc", "hang_viet_lai"])
    nhom_mr = {}
    for d in DS:
        o, q = data[d][BASE], data[d][cfg("raw", "reformulated")]
        dl, mot, g0 = {}, set(), nhom(o)
        n = [0, 0, 0, 0, 0.0, 0.0]
        for i in o:
            g = giai_nghia(tach(o[i]["input"]), tach(q[i]["input"]))
            if g:
                x, y = rr(o[i]), rr(q[i])
                dl[i] = y - x
                if len(g) == 1:
                    mot.add(i)
                n[0] += 1; n[1] += y > x; n[2] += y < x; n[3] += y == x; n[4] += x; n[5] += y
                w.writerow([d, i, o[i]["input"], q[i]["input"], "; ".join(f"{s}={t}" for s, t in g), rank(o[i]), rank(q[i])])
        nhom_mr[d] = (dl, [y for y in ([i for i in x if i in dl] for x in g0) if y], n, mot)
        khong_doi = sum(tach(o[i]["input"]) == tach(q[i]["input"]) for i in o)
        check.setdefault("mo_rong", {})[d] = dict(n=n[0], tang=n[1], giam=n[2], giu=n[3], mrr_goc=100 * n[4] / n[0] if n[0] else None,
                                                  mrr_q=100 * n[5] / n[0] if n[0] else None, khong_doi=khong_doi)
rows = []
khac = [d for d in DS if d not in ("CSConDa", "ViRHE4QA") and nhom_mr[d][0]]
for ten, bo in [("CSConDa", ["CSConDa"]), ("ViRHE4QA", ["ViRHE4QA"]), (f"{len(khac)} bộ khác", khac), ("Tổng", DS)]:
    dl = {(d, i): v for d in bo for i, v in nhom_mr[d][0].items()}
    g = [[(d, i) for i in x] for d in bo for x in nhom_mr[d][1]]
    n = [sum(nhom_mr[d][2][k] for d in bo) for k in range(6)]
    t = bootstrap(dl, g)
    check.setdefault("mo_rong_ci", {})[ten] = [*n, len(g), *t]
    # độ nhạy: chỉ giữ truy vấn có đúng một phép thay
    dl1 = {k: v for k, v in dl.items() if k[1] in nhom_mr[k[0]][3]}
    g1 = [y for y in ([k for k in x if k in dl1] for x in g) if y]
    t1 = bootstrap(dl1, g1)
    check.setdefault("mo_rong_mot_phep_thay", {})[ten] = [len(dl1), len(g1), *t1]
    if ten == "Tổng":
        rows.append("\\hline")
    ci = f"{t[0]:+.2f} [{t[1]:.2f}, {t[2]:.2f}]" if n[0] >= 30 else f"{t[0]:+.2f}"
    ci1 = f"{t1[0]:+.2f} [{t1[1]:.2f}, {t1[2]:.2f}]" if len(dl1) >= 30 else f"{t1[0]:+.2f}"
    rows.append(f"{ten} & {n[0]} & {n[1]} & {n[2]} & {n[3]} & {100*n[4]/n[0]:.2f} & {100*n[5]/n[0]:.2f} & {ci} & {len(dl1)} & {ci1} \\\\")
write("tab_expansion.tex", "Ảnh hưởng của các phép thay viết tắt trên những truy vấn mà bản viết lại chỉ khác ở một hoặc nhiều phép thay này (E5+BM25, văn bản gốc; MRR@10, \\%). "
      "Tăng, giảm, giữ: số truy vấn theo RR@10. $\\Delta$: điểm phần trăm, CI 95\\% bootstrap theo cụm, chỉ tính khi có ít nhất 30 truy vấn. "
      "Hai cột cuối chỉ giữ truy vấn có đúng một phép thay.",
      "tab:expansion", "lrrrrccc|rc", "\\textbf{Bộ dữ liệu} & $n$ & \\textbf{Tăng} & \\textbf{Giảm} & \\textbf{Giữ} & \\textbf{Gốc} & "
      "\\textbf{Giải nghĩa} & $\\Delta$ \\textbf{[CI 95\\%]} & $n_1$ & $\\Delta_1$ \\textbf{[CI 95\\%]}", rows)
with open(os.path.join(OUT, "check_extra.json"), "w", encoding="utf-8") as f:
    json.dump(check, f, ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "used_runs_extra.tsv"), "w", encoding="utf-8") as f:
    for d, c in sorted(dung):
        f.write(f"orig / {d} / {c}\t{rid[d, c]}\n")
for k, v in check.items():
    print(k, json.dumps(v, ensure_ascii=False))
