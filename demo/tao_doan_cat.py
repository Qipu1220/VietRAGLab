"""Tạo cache/chia_doan từ văn bản gốc và độ dài đích đã phát hành trong xep_hang/.

Chạy: uv run python tao_doan_cat.py [bộ ...]   sau build_index.py
Cho cùng các đoạn C như bo_sung_rc.py mà không cần đoạn trích do mô hình thương mại sinh.
"""
import json
import os
import sys

import numpy as np

import loi
from bo_sung import chia_doan


def doan_cua(bo):
    z = np.load(os.path.join(loi.CACHE, bo + ".npz"), allow_pickle=True)
    dich = loi._rut_gon(bo)["dich_doan_cat"]
    return [(m, d) for m, t in zip(z["ma"].tolist(), z["vb"].tolist()) for d in chia_doan(t, dich[m])]


def main():
    from build_index import encode, load_e5
    thu_muc = os.path.join(loi.CACHE, "chia_doan")
    os.makedirs(thu_muc, exist_ok=True)
    m = load_e5()
    for bo in sys.argv[1:] or loi.TEP:
        ds = doan_cua(bo)
        np.save(os.path.join(thu_muc, bo + ".npy"), encode(m, [t for _, t in ds], "passage: "))
        with open(os.path.join(thu_muc, bo + ".json"), "w", encoding="utf-8") as f:
            json.dump(ds, f, ensure_ascii=False)
        print(bo, len(ds), "đoạn", flush=True)


if __name__ == "__main__":
    main()
