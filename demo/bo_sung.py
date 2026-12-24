"""Hai thực nghiệm bổ sung theo GIAO_THUC_BO_SUNG.md: đối chứng chia đoạn và truy vấn chưa quan sát.

Chạy: uv run python bo_sung.py [--dem]     (--dem: chỉ đếm truy vấn mới)
Đầu ra: ket_qua_bo_sung.json (RR@10 từng truy vấn của mọi phương án).
"""
import collections
import csv
import json
import os
import random
import re
import sys
import time

import numpy as np

import loi
from bm25 import BM25

HERE = os.path.dirname(os.path.abspath(__file__))
CAU = re.compile(r"(?<=[.!?;:])\s+|\n+")


def chuan_hoi(s):
    return loi.khoa(s).lower()


def truy_van_moi(bo, ma, vb, tv, toi_da=1000):
    import tiktoken
    enc = tiktoken.get_encoding("cl100k_base")
    vi_tri = {loi.khoa(t): i for i, t in enumerate(vb)}
    cu = {chuan_hoi(p["input"]) for p in tv.values()}
    nhom = collections.OrderedDict()
    with open(os.path.join(loi.NGUON, loi.TEP[bo]), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            c, h = r["context"], chuan_hoi(r["question"])
            if not h or h in cu:
                continue
            t = enc.encode(c, disallowed_special=()) if len(c) > loi.MAX_TOKENS else []
            i = vi_tri.get(loi.khoa(enc.decode(t[:loi.MAX_TOKENS]) if len(t) > loi.MAX_TOKENS else c))
            if i is not None:
                nhom.setdefault(h, [r["question"].strip(), set()])[1].add(i)
    ds = list(nhom.values())
    if len(ds) > toi_da:
        ds = random.Random(42).sample(ds, toi_da)
    return ds, len(nhom)


def chia_doan(vb, dich):
    ra, cum = [], []
    for cau in CAU.split(vb):
        w = cau.split()
        while len(w) > 2 * dich:
            if cum:
                ra.append(cum)
                cum = []
            ra.append(w[:dich])
            w = w[dich:]
        cum = cum + w
        if len(cum) >= dich:
            ra.append(cum)
            cum = []
    if cum:
        ra.append(cum)
    return [" ".join(x) for x in ra]


def main():
    dem = "--dem" in sys.argv
    runs = loi.danh_sach_run()
    if not dem:
        from build_index import encode, load_e5
        m = load_e5()
    kq = {}
    for bo in loi.TEP:
        t0 = time.time()
        z = np.load(os.path.join(loi.CACHE, bo + ".npz"), allow_pickle=True)
        ma, vb, D = list(z["ma"]), list(z["vb"]), z["D"]
        tv = loi.du_doan(runs[bo, "p1-e5-bm25"])
        moi, tong = truy_van_moi(bo, ma, vb, tv)
        print(bo, "truy vấn mới:", tong, "dùng", len(moi), flush=True)
        if dem:
            continue
        E = loi.DoanTrich(bo, ma)
        dai = collections.defaultdict(list)
        for i, t in zip(E.cha, E.vb):
            dai[i].append(len(t.split()))
        tb = np.mean([x for v in dai.values() for x in v])
        doan, cha = [], []
        for i, t in enumerate(vb):
            d = chia_doan(t, max(1, round(np.mean(dai[i]) if i in dai else tb)))
            doan += d
            cha += [i] * len(d)
        C = loi.DoanTrich.__new__(loi.DoanTrich)
        C.V, C.cha, C.vb, C.n = encode(m, doan, "passage: ", 64), np.array(cha), doan, len(ma)
        bm = BM25([loi.tach_tu(t) for t in vb])
        vt = {x: i for i, x in enumerate(ma)}
        tap = {"cu": ([(k, p["input"], {vt[g] for g in p["gold"] if g in vt}) for k, p in tv.items()],
                      z["Q"][[list(z["qid"]).index(k) for k in tv]])}
        if len(moi) >= 100:
            tap["moi"] = ([(f"moi-{j}", h, g) for j, (h, g) in enumerate(moi)],
                          encode(m, [h for h, _ in moi], "query: "))
        kq[bo] = {"so_doan_C": len(doan), "so_doan_E": len(E.vb), "tong_moi": tong,
                  "dai_C": float(np.mean([len(x.split()) for x in doan])), "dai_E": float(tb), "tap": {}}
        for ten, (ds, Q) in tap.items():
            ra = []
            for (k, h, g), q in zip(ds, Q):
                raw, b = D @ q, bm.diem(loi.tach_tu(h))
                e, c = E.gom(q)[0], C.gom(q)[0]
                pa = {"R": raw, "RE": loi.hop_nhat_re(raw, e), "RC": loi.hop_nhat_re(raw, c)}
                ra.append({"id": k, "q": h, "gold": sorted(int(x) for x in g),
                           **{n: loi.rr10(list(loi.xep_hang(loi.ket_hop(x, b), 10)), g) for n, x in pa.items()}})
            kq[bo]["tap"][ten] = ra
        print(f"  xong {time.time() - t0:.0f} s, C {len(doan)} đoạn, E {len(E.vb)}", flush=True)
        with open(os.path.join(HERE, "ket_qua_bo_sung.json"), "w", encoding="utf-8") as f:
            json.dump(kq, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
