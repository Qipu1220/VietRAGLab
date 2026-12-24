"""Mã hóa kho của các bộ dữ liệu bằng E5 và lưu vào cache/.

Chạy: uv run python lap_chi_muc.py [bộ ...]   (mặc định: cả mười bộ)
"""
import os
import sys
import time

import numpy as np

import loi

MO_HINH = "intfloat/multilingual-e5-large"
PHIEN_BAN = "3d7cfbdacd47fdda877c5cd8a79fbcc4f2a574f3"


def nap_e5():
    import torch
    from sentence_transformers import SentenceTransformer
    tb = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
    try:  # đã tải trước đó thì không cần mạng
        m = SentenceTransformer(MO_HINH, revision=PHIEN_BAN, device=tb, local_files_only=True)
    except OSError:
        m = SentenceTransformer(MO_HINH, revision=PHIEN_BAN, device=tb)
    m.max_seq_length = 512
    return m


def ma_hoa(m, vb, tien_to, lo=16):
    return m.encode([tien_to + x for x in vb], batch_size=lo, normalize_embeddings=True,
                    convert_to_numpy=True, show_progress_bar=False).astype(np.float32)


def main():
    os.makedirs(loi.CACHE, exist_ok=True)
    runs = loi.danh_sach_run()
    m = nap_e5()
    print("Thiết bị:", m.device, flush=True)
    for bo in sys.argv[1:] or loi.TEP:
        tv = loi.du_doan(runs[bo, "p1-bm25"])
        ma, vb, _ = loi.doc_kho(bo, tv)
        t = time.time()
        D = ma_hoa(m, vb, "passage: ")
        Q = ma_hoa(m, [p["input"] for p in tv.values()], "query: ")
        np.savez(os.path.join(loi.CACHE, bo + ".npz"), D=D, Q=Q, ma=np.array(ma), vb=np.array(vb, dtype=object),
                 qid=np.array(list(tv)))
        print(f"{bo}: {len(ma)} tài liệu, {len(tv)} truy vấn, {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
