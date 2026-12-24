#!/usr/bin/env python3
"""Phân rã truy vấn thất bại của cấu hình đề xuất từ các bảng xếp hạng đã lưu (mục 4.14).

Chạy từ thư mục gốc workspace, sau gen_tables.py, bằng môi trường của demo:
    demo/.venv/bin/python -I analysis/gen_loi.py
Đầu ra: Tables/tab_loi_doi.tex, Tables/tab_loi_nhom.tex, Tables/check_loi.json.

Thất bại: không có tài liệu có nhãn trong 10 kết quả đầu. Không dùng nhãn thủ công.
"""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Tables")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(HERE, "..", "demo"))
import numpy as np  # noqa: E402

import loi  # noqa: E402

DS = ["CSConDa", "EduCoQA", "VlogQA", "ViRe4MRC", "ViRHE4QA",
      "ALQAC", "ZaloLegalQA", "ViNewsQA", "ViMedAQA", "UIT-ViQuAD"]
run = loi.danh_sach_run()
CH = sorted(set.intersection(*({c for b, c in run if b == d} for d in DS)))
F = loi.FULL
DOI = [("Dùng truy vấn gốc thay cho $Q$", F.replace("reformulated", "original")),
       ("Bỏ BM25", F.replace("-bm25", "-dense")),
       ("Bỏ văn bản gốc $R$", F.replace("-raw", "")),
       ("Bỏ đoạn trích $E$", F.replace("-extraction", "")),
       ("Bỏ câu hỏi neo $A$", F.replace("-anchors", "")),
       ("Bỏ E5", F.replace("-e5", "")),
       ("Bỏ OpenAI", F.replace("-openai", "")),
       ("Bỏ AITeamVN", F.replace("-aiteamvn", "")),
       ("Bỏ Jina", F.replace("-jina", ""))]
assert all(c in CH for _, c in DOI), "thiếu cấu hình"


def dung(p):
    return any(m in p["gold"] for m in p["pred"][:10])


def phu(q, vb):
    """Tỷ lệ từ khác nhau của truy vấn xuất hiện trong tài liệu."""
    t = set(loi.tach_tu(q))
    return len(t & set(loi.tach_tu(vb))) / len(t) if t else None


sua, hong = collections.Counter(), collections.Counter()
theo_bo = {}
nhom = {d: collections.Counter() for d in DS}
do_phu = collections.defaultdict(list)
n = 0
for d in DS:
    ok = {c: {q: dung(p) for q, p in loi.du_doan(run[d, c]).items()} for c in CH}
    z = np.load(os.path.join(loi.CACHE, d + ".npz"), allow_pickle=True)
    vb = dict(zip(z["ma"].tolist(), z["vb"].tolist()))
    for q, p in loi.du_doan(run[d, F]).items():
        n += 1
        for ten, c in DOI:
            if ok[F][q] != ok[c][q]:
                (hong if ok[F][q] else sua)[ten] += 1
                theo_bo.setdefault(ten, {}).setdefault(d, [0, 0])[int(ok[F][q])] += 1
        if ok[F][q]:
            g = "dung"
        elif any(ok[c][q] for _, c in DOI):
            g = "mot"
        elif any(ok[c][q] for c in CH):
            g = "khac"
        else:
            g = "khong"
        nhom[d][g] += 1
        x = phu(p["input"], vb[p["gold"][0]]), phu(p["input"], vb[p["pred"][0]])
        if None not in x:
            do_phu[g].append(x)
            do_phu[d + " / " + g].append(x)
tb = sum(v for d in DS for k, v in nhom[d].items() if k != "dung")
assert (n, tb) == (9041, 1697)


def bang(ten, ngan, chu_thich, nhan, cot, dau, dong):
    with open(os.path.join(OUT, ten), "w", encoding="utf-8") as f:
        f.write("% Tệp sinh tự động bởi scripts/gen_loi.py -- không sửa tay.\n"
                "\\begin{table}[t]\n\\centering\n\\caption[" + ngan + "]{" + chu_thich + "}\n\\label{" + nhan
                + "}\n\\footnotesize\n\\begin{tabular}{" + cot + "}\n\\hline\n" + dau + "\\\\\n\\hline\n"
                + "\n".join(x if x == "\\hline" else x + "\\\\" for x in dong) + "\n\\hline\n\\end{tabular}\n\\end{table}\n")


def dau(x):
    return f"$-${-x}" if x < 0 else f"+{x}" if x else "0"


bang("tab_loi_doi.tex", "Truy vấn được sửa và bị hỏng khi đổi một thành phần",
     "Số truy vấn đổi trạng thái khi đổi đúng một thành phần của cấu hình đề xuất, trên 9041 truy vấn. "
     "Được sửa: từ thất bại thành có tài liệu liên quan trong top 10. Bị hỏng: chiều ngược lại.",
     "tab:loidoi", "lrrr", "\\textbf{Thay đổi} & \\textbf{Được sửa} & \\textbf{Bị hỏng} & \\textbf{Chênh lệch}",
     [f"{t} & {sua[t]} & {hong[t]} & {dau(sua[t] - hong[t])}" for t, _ in DOI])
T = sum(nhom.values(), collections.Counter())


def hang(ten, c):
    t = c["mot"] + c["khac"] + c["khong"]
    o = [f"{c[k]} ({100 * c[k] / t:.1f})" if t else "0" for k in ("mot", "khac", "khong")]
    return f"{ten} & {t} & " + " & ".join(o)


bang("tab_loi_nhom.tex", "Phân rã truy vấn thất bại theo khả năng sửa bằng cấu hình khác",
     "Phân rã truy vấn thất bại của cấu hình đề xuất: số truy vấn (\\% trong các truy vấn thất bại của bộ). "
     f"Ba nhóm loại trừ nhau, xét trên {len(CH)} cấu hình có đủ ở mười bộ.",
     "tab:loinhom", "lrrrr",
     "\\textbf{Bộ dữ liệu} & \\textbf{Thất bại} & \\textbf{Đổi một thành phần} & \\textbf{Chỉ cấu hình khác} & \\textbf{Mọi cấu hình đều hỏng}",
     [hang(d, nhom[d]) for d in DS] + ["\\hline", hang("Tổng", T)])
kq = {"so_cau_hinh": len(CH), "sua": sua, "hong": hong, "theo_bo": theo_bo, "nhom": nhom, "tong": T,
      "do_phu": {g: {"n": len(v), "tb_nhan": statistics.mean(x for x, _ in v), "tb_hang1": statistics.mean(y for _, y in v),
                     "hang1_cao_hon": sum(y > x for x, y in v), "nhan_cao_hon": sum(x > y for x, y in v)}
                 for g, v in do_phu.items()}}
with open(os.path.join(OUT, "check_loi.json"), "w", encoding="utf-8") as f:
    json.dump(kq, f, ensure_ascii=False, indent=1)
