"""Xuất bản rút gọn, không kèm văn bản, của dữ liệu đã lưu để phát hành cùng mã nguồn.

Chạy: uv run python xuat_xep_hang.py     (cần thư mục kết quả đầy đủ, nguon/ và cache/)
Đầu ra: xep_hang/<bộ>.json.gz (mã truy vấn, số dòng trong tệp ViRE, nhãn, 100 mã đầu của mỗi cấu hình
và độ dài đích của đoạn cắt theo tài liệu).
"""
import collections
import csv
import gzip
import json
import os

import numpy as np

import loi
import may_chu

CAU_HINH = [c for _, c in {**may_chu.TRUC_TIEP, **may_chu.DA_LUU}.values() if c]


def so_dong(bo, goc):
    """Số dòng trong tệp nguồn của mỗi truy vấn: cách khớp mã giống loi.doc_kho."""
    with open(os.path.join(loi.NGUON, loi.TEP[bo]), encoding="utf-8-sig", newline="") as f:
        nguon = list(csv.DictReader(f))
    theo_hoi = collections.defaultdict(list)
    for i, r in enumerate(nguon):
        theo_hoi[r["question"].strip()].append(i)
    ra = []
    for q, p in goc.items():
        ds = theo_hoi[p["input"].strip()]
        dung = [i for i in ds if q in (str(i), nguon[i].get("qid"), nguon[i].get("id")) or q.endswith(f"#source-row-{i}")]
        uu_tien = [i for i in dung if nguon[i].get("doc_id") in p["gold"]] or dung or ds
        ra.append(uu_tien[0])
    return ra


def main():
    os.makedirs(loi.XEP_HANG, exist_ok=True)
    run = loi.danh_sach_run()
    for bo in loi.TEP:
        ds = {c: loi.du_doan(run[bo, c]) for c in CAU_HINH}
        goc = ds["p1-bm25"]
        ma = np.load(os.path.join(loi.CACHE, bo + ".npz"), allow_pickle=True)["ma"].tolist()
        E = loi.DoanTrich(bo, ma)
        dai = collections.defaultdict(list)
        for i, t in zip(E.cha, E.vb):
            dai[i].append(len(t.split()))
        tb = np.mean([x for v in dai.values() for x in v])
        dich = {m: max(1, round(np.mean(dai[i]) if i in dai else tb)) for i, m in enumerate(ma)}
        ra = {"id": list(goc), "dong": so_dong(bo, goc), "nhan": [p["gold"] for p in goc.values()],
              "xep_hang": {c: [ds[c][q]["pred"] for q in goc] for c in CAU_HINH}, "dich_doan_cat": dich}
        with open(os.path.join(loi.XEP_HANG, bo + ".json.gz"), "wb") as g:
            with gzip.GzipFile(fileobj=g, mode="wb", mtime=0, filename="") as f:
                f.write(json.dumps(ra, ensure_ascii=False, separators=(",", ":")).encode())
        print(bo, len(goc), os.path.getsize(os.path.join(loi.XEP_HANG, bo + ".json.gz")) // 1000, "KB", flush=True)


if __name__ == "__main__":
    main()
