"""Phần C của GIAO_THUC_BO_SUNG.md: R+C với truy vấn không dấu, thời gian và dung lượng của R+C.

Chạy: uv run python bo_sung_rc.py
Đầu ra: ket_qua_rc.json và cache/chia_doan/<bộ>.{npy,json} (đoạn C và véc-tơ E5).
"""
import collections
import json
import os
import time

import numpy as np

import loi
from bm25 import BM25
from bo_sung import chia_doan
from build_index import encode, load_e5

HERE = os.path.dirname(os.path.abspath(__file__))
DICH = os.path.join(loi.CACHE, "chia_doan")


def run_khong_dau():
    ra = {}
    with open(loi.USED, encoding="utf-8") as f:
        for dong in f:
            mo_ta, rid = dong.rstrip("\n").split("\t")
            p = mo_ta.split(" / ")
            if len(p) == 3 and p[0] == "unacc":
                ra[p[1], p[2]] = rid
    return ra


def main():
    os.makedirs(DICH, exist_ok=True)
    goc, kd = loi.danh_sach_run(), run_khong_dau()
    m = load_e5()
    kq = {}
    for bo in loi.TEP:
        z = np.load(os.path.join(loi.CACHE, bo + ".npz"), allow_pickle=True)
        ma, vb, D = list(z["ma"]), list(z["vb"]), z["D"]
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
        t0 = time.time()
        V = encode(m, doan, "passage: ", 64)
        giay_ma_hoa = time.time() - t0
        np.save(os.path.join(DICH, bo + ".npy"), V)
        with open(os.path.join(DICH, bo + ".json"), "w", encoding="utf-8") as f:
            json.dump([[ma[i], t] for i, t in zip(cha, doan)], f, ensure_ascii=False)
        C = loi.DoanTrich.__new__(loi.DoanTrich)
        C.V, C.cha, C.vb, C.n = V, np.array(cha), doan, len(ma)
        bm = BM25([loi.tach_tu(t) for t in vb])
        vt = {x: i for i, x in enumerate(ma)}

        def diem(q, h, pa):
            raw, b = D @ q, bm.diem(loi.tach_tu(h))
            x = raw if pa == "R" else loi.hop_nhat_re(raw, (E if pa == "RE" else C).gom(q)[0])
            return loi.xep_hang(loi.ket_hop(x, b), 10)

        tv = loi.du_doan(kd[bo, "p1-e5-bm25"])
        Q = encode(m, [p["input"] for p in tv.values()], "query: ")
        ra = []
        for (k, p), q in zip(tv.items(), Q):
            g = {vt[x] for x in p["gold"] if x in vt}
            ra.append({"id": k, "q": p["input"], "gold": sorted(g),
                       **{n: loi.rr10(list(diem(q, p["input"], n)), g) for n in ("R", "RC", "RE")}})
        cau = [p["input"] for p in loi.du_doan(goc[bo, "p1-e5-bm25"]).values()][:100]
        ms = {}
        for pa in ("R", "RC", "RE"):
            do = []
            for h in cau[:10] + cau:
                t = time.perf_counter()
                diem(encode(m, [h], "query: ")[0], h, pa)
                do.append(1000 * (time.perf_counter() - t))
            ms[pa] = {"p50": float(np.median(do[10:])), "p95": float(np.percentile(do[10:], 95))}
        kq[bo] = {"so_doan": {"R": len(ma), "C": len(doan), "E": len(E.vb)},
                  "MB": {"R": D.nbytes / 1e6, "C": V.nbytes / 1e6, "E": E.V.shape[0] * E.V.shape[1] * 4 / 1e6},
                  "giay_ma_hoa_C": giay_ma_hoa, "ms": ms, "khong_dau": ra}
        print(bo, {n: round(100 * np.mean([r[n] for r in ra]), 2) for n in ("R", "RC", "RE")},
              f"mã hóa C {giay_ma_hoa:.0f} s", {k: round(v["p50"], 1) for k, v in ms.items()}, flush=True)
        with open(os.path.join(HERE, "ket_qua_rc.json"), "w", encoding="utf-8") as f:
            json.dump(kq, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
