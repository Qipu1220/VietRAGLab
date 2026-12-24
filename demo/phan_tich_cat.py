"""Hậu nghiệm: tách tác động của R+C theo việc E5 có cắt tài liệu đúng ở 512 token hay không.

Chạy sau bo_sung.py: uv run python phan_tich_cat.py  ->  ket_qua_cat.json
"""
import json
import os

import numpy as np
from transformers import AutoTokenizer

import loi
from build_index import MODEL_NAME, MODEL_REVISION

HERE = os.path.dirname(os.path.abspath(__file__))
tok = AutoTokenizer.from_pretrained(MODEL_NAME, revision=MODEL_REVISION, local_files_only=True)
KQ = json.load(open(os.path.join(HERE, "ket_qua_bo_sung.json"), encoding="utf-8"))
ra = {}
for bo in loi.TEP:
    vb = np.load(os.path.join(loi.CACHE, bo + ".npz"), allow_pickle=True)["vb"]
    dai = np.array([len(tok("passage: " + t, truncation=False)["input_ids"]) for t in vb]) > 512
    ra[bo] = {"tai_lieu_bi_cat": float(100 * dai.mean())}
    for tap, ds in KQ[bo]["tap"].items():
        # truy vấn thuộc nhóm "bị cắt" khi mọi tài liệu đúng của nó đều dài hơn giới hạn
        c = np.array([all(dai[g] for g in r["gold"]) for r in ds])
        ra[bo][tap] = {t: {"n": int(m.sum()), **{f"{x}-{y}": float(100 * np.mean([r[x] - r[y] for r, k in zip(ds, m) if k])) if m.any() else None
                                                    for x, y in (("RC", "R"), ("RE", "R"), ("RE", "RC"))}}
                       for t, m in (("cat", c), ("khong_cat", ~c))}
# CI bootstrap theo cụm (hàm của analysis/thong_ke.py) cho nhóm không bị cắt, và số câu mới gần trùng câu cũ (Jaccard >= 0.6)
import sys
sys.path.insert(0, os.path.join(HERE, "..", "analysis"))
import thong_ke as gx
for bo in loi.TEP:
    vb = np.load(os.path.join(loi.CACHE, bo + ".npz"), allow_pickle=True)["vb"]
    dai = [len(tok("passage: " + t, truncation=False)["input_ids"]) > 512 for t in vb]
    for tap, ds in KQ[bo]["tap"].items():
        for ten, giu in (("cat", True), ("khong_cat", False)):
            P = {r["id"]: r for r in ds if all(dai[g] for g in r["gold"]) == giu}
            if len(P) >= 30:
                nh = gx.nhom({i: {"gold": [str(x) for x in r["gold"]], "input": r["q"]} for i, r in P.items()})
                ra[bo][tap][ten]["CI RC-R"] = gx.bootstrap({i: r["RC"] - r["R"] for i, r in P.items()}, nh)[:3]
    if "moi" in KQ[bo]["tap"]:
        cu = [set(loi.tach_tu(r["q"])) for r in KQ[bo]["tap"]["cu"]]
        moi = {r["id"]: r for r in KQ[bo]["tap"]["moi"]}
        gan = set()
        for i, r in moi.items():
            q = set(loi.tach_tu(r["q"]))
            if any(len(q & c) >= 0.6 * len(q | c) for c in cu):
                gan.add(i)
        P = {i: r for i, r in moi.items() if i not in gan}
        nh = gx.nhom({i: {"gold": [str(x) for x in r["gold"]], "input": r["q"]} for i, r in P.items()})
        ra[bo]["gan_trung"] = len(gan)
        ra[bo]["RE-R bỏ gần trùng"] = gx.bootstrap({i: r["RE"] - r["R"] for i, r in P.items()}, nh)[:3]
json.dump(ra, open(os.path.join(HERE, "ket_qua_cat.json"), "w"), ensure_ascii=False, indent=1)
for b, v in ra.items():
    print(b, "cắt %.1f%%" % v["tai_lieu_bi_cat"], {t: {k: (x["n"], x["RC-R"] and round(x["RC-R"], 2), x["RE-RC"] and round(x["RE-RC"], 2)) for k, x in v[t].items()} for t in v if t in ("cu", "moi")})
