"""Lõi truy xuất của chương trình minh họa.

Dựng lại kho q1000 của đợt chính từ tệp nguồn ViRE và danh sách truy vấn đã lưu,
rồi tính BM25, E5 và E5+BM25 theo mục 3.5 của khóa luận.
"""
import csv
import functools
import gzip
import hashlib
import json
import os
import re
import sys
import unicodedata

import numpy as np

csv.field_size_limit(sys.maxsize)
HERE = os.path.dirname(os.path.abspath(__file__))
KETQUA = os.environ.get("VIETRAGLAB_EXPORT", os.path.join(HERE, "..", "ThongTinKLTN", "KetQua"))
USED = os.path.join(HERE, "..", "analysis", "Tables", "used_runs.tsv")
NGUON = os.path.join(HERE, "nguon", "data")
CACHE = os.path.join(HERE, "cache")
XEP_HANG = os.path.join(HERE, "xep_hang")  # bản rút gọn của các bảng xếp hạng, do xuat_xep_hang.py tạo
FULL = "p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25"

# Tệp nguồn trong kho ViRE, commit dfd092cf
TEP = {
    "CSConDa": "CSConDa.csv", "EduCoQA": "EduCoQA.csv", "VlogQA": "VlogQA_2.csv",
    "ViRe4MRC": "ViRe4MRC_v2.csv", "ViRHE4QA": "ViRHE4QA_v2.csv", "ALQAC": "ALQAC.csv",
    "ZaloLegalQA": "ZaloLegalQA/dataset.csv", "ViNewsQA": "ViNewsQA.csv",
    "ViMedAQA": "ViMedAQA_v2.csv", "UIT-ViQuAD": "UIT-ViQuAD2.csv",
}
MAX_TOKENS = 8192
_CTRL = re.compile(r"[\x00-\x1F\x7F]")
_TOK = re.compile(r"[0-9A-Za-zÀ-ỹ_]+")


def tach_tu(s):
    return _TOK.findall((s or "").lower())


def khoa(s):
    """Khóa loại trùng của ViRE: NFKC, bỏ ký tự điều khiển và ký tự ẩn, gộp khoảng trắng."""
    s = _CTRL.sub("", unicodedata.normalize("NFKC", s))
    for ch in "\u200b\u200c\u200d\ufeff":
        s = s.replace(ch, "")
    return re.sub(r"\s+", " ", s.strip())


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def danh_sach_run():
    """{(bộ, cấu hình): run_id} của đợt chính, lấy từ Tables/used_runs.tsv.

    Không có tệp này thì dùng bản rút gọn trong xep_hang/; khi đó run_id là cặp (bộ, cấu hình).
    """
    if not os.path.exists(USED):
        return {(bo, c): (bo, c) for bo in TEP for c in _rut_gon(bo)["xep_hang"]}
    out = {}
    with open(USED, encoding="utf-8") as f:
        for dong in f:
            mo_ta, rid = dong.rstrip("\n").split("\t")
            p = mo_ta.split(" / ")
            if len(p) == 3 and p[0] == "orig":
                out[p[1], p[2]] = rid
    return out


@functools.lru_cache(maxsize=None)
def _rut_gon(bo):
    with gzip.open(os.path.join(XEP_HANG, bo + ".json.gz"), "rt", encoding="utf-8") as f:
        return json.load(f)


def _du_doan_rut_gon(bo, cau_hinh):
    """Bản rút gọn không chứa văn bản: câu hỏi gốc lấy lại từ tệp nguồn ViRE theo số dòng.

    Truy vấn đã viết lại không được phát hành nên trường input của các cấu hình đó là None.
    """
    z = _rut_gon(bo)
    with open(os.path.join(NGUON, TEP[bo]), encoding="utf-8-sig", newline="") as f:
        nguon = list(csv.DictReader(f))
    viet_lai = "reformulated" in cau_hinh
    return {q: {"id": q, "input": None if viet_lai else nguon[d]["question"], "gold": g, "pred": p}
            for q, d, g, p in zip(z["id"], z["dong"], z["nhan"], z["xep_hang"][cau_hinh])}


def du_doan(rid):
    if isinstance(rid, tuple):
        return _du_doan_rut_gon(*rid)
    with open(os.path.join(KETQUA, "runs", rid, "pred_eval.jsonl"), encoding="utf-8") as f:
        return {j["id"]: j for j in map(json.loads, f)}


def rr10(ds, nhan):
    """Nghịch đảo thứ hạng của tài liệu có nhãn đầu tiên trong mười kết quả đầu."""
    return next((1 / i for i, m in enumerate(ds[:10], 1) if m in nhan), 0.0)


def doc_kho(bo, truy_van):
    """Trả về (mã tài liệu, văn bản, số câu hỏi khớp nguồn) theo thứ tự mẫu đã lưu."""
    import tiktoken
    enc = tiktoken.get_encoding("cl100k_base")
    with open(os.path.join(NGUON, TEP[bo]), encoding="utf-8-sig", newline="") as f:
        nguon = list(csv.DictReader(f))
    kho_ma = {x for p in truy_van.values() for x in p["pred"] + p["gold"]} | {""}
    # Mã truy vấn là chỉ số dòng hoặc cột định danh, tùy bộ: chọn cách khớp nhiều câu hỏi nhất.
    ung_vien = [{str(i): r for i, r in enumerate(nguon)}]
    for c in ("qid", "id"):
        if c in nguon[0]:  # định danh lặp lại (ZaloLegalQA): giữ dòng đầu có mã nằm trong kho đã lưu
            m = {}
            for i, r in enumerate(nguon):
                if r[c] not in m or m[r[c]].get("doc_id", "") not in kho_ma:
                    m[r[c]] = r
                m[f"{r[c]}#source-row-{i}"] = r
            ung_vien.append(m)
    khop = [sum(q in m and m[q]["question"].strip() == p["input"].strip()
                for q, p in truy_van.items()) for m in ung_vien]
    theo_ma = ung_vien[khop.index(max(khop))]
    ma, vb, thay = [], [], set()
    gold = [p["gold"][0] for p in truy_van.values()]
    chon = [theo_ma[q] for q in truy_van]
    co = {r.get("doc_id") for r in chon}
    for r in nguon:  # bổ sung tài liệu có trong kho đã lưu nhưng chưa được câu hỏi nào kéo vào
        if r.get("doc_id") in kho_ma - co - {""}:
            co.add(r["doc_id"])
            chon.append(r)
    for i, dong in enumerate(chon):
        ctx = dong["context"]
        t = enc.encode(ctx, disallowed_special=())
        if len(t) > MAX_TOKENS:
            ctx = enc.decode(t[:MAX_TOKENS])
        k = khoa(ctx)
        if k not in thay:
            thay.add(k)
            ma.append(dong.get("doc_id") or gold[i])
            vb.append(ctx)
    return ma, vb, max(khop)


def minmax(x):
    """Chuẩn hóa trên các điểm hữu hạn. Tài liệu vắng mặt trong kênh giữ -inf."""
    co = np.isfinite(x)
    ra = np.full(len(x), -np.inf)
    if co.any():
        lo, hi = x[co].min(), x[co].max()
        ra[co] = 0.0 if hi - lo <= 0 else (x[co] - lo) / (hi - lo)
    return ra


def tong_huu_han(kenh, trong_so):
    """Tổng có trọng số bỏ qua kênh vắng mặt, công thức eq:finite của khóa luận."""
    ra, co = np.zeros(len(kenh[0])), np.zeros(len(kenh[0]), dtype=bool)
    for x, w in zip(kenh, trong_so):
        h = np.isfinite(x)
        ra[h] += w * x[h]
        co |= h
    ra[~co] = -np.inf
    return ra


class DoanTrich:
    """Đơn vị ngắn của tài liệu kèm véc-tơ E5.

    cache/doan_trich: đoạn trích E đã sinh ở đợt chính, chép từ VietRAGLab.
    cache/chia_doan: đoạn C cắt từ văn bản gốc, do bo_sung_rc.py tạo.
    """

    def __init__(self, bo, ma, thu_muc="doan_trich"):
        goc = os.path.join(CACHE, thu_muc, bo)
        self.V = np.load(goc + ".npy").astype(np.float32)
        with open(goc + ".json", encoding="utf-8") as f:
            ban_ghi = json.load(f)
        vi_tri = {m: i for i, m in enumerate(ma)}
        self.cha = np.array([vi_tri[m] for m, _ in ban_ghi])
        self.vb = [t for _, t in ban_ghi]
        self.n = len(ma)
        if len(self.V) != len(self.vb):
            raise ValueError(f"{bo}: số véc-tơ và số đoạn trích khác nhau")

    @staticmethod
    def co(bo, thu_muc="doan_trich"):
        return all(os.path.exists(os.path.join(CACHE, thu_muc, bo + d)) for d in (".npy", ".json"))

    def gom(self, q):
        """Điểm cao nhất của các đoạn trích thuộc mỗi tài liệu, và điểm từng đoạn."""
        d = self.V @ q
        ra = np.full(self.n, -np.inf)
        np.maximum.at(ra, self.cha, d)
        return ra, d

    def doan_tot_nhat(self, i, d):
        """Đoạn trích khớp truy vấn nhất của tài liệu thứ i, hoặc None."""
        j = np.flatnonzero(self.cha == i)
        return self.vb[j[np.argmax(d[j])]] if len(j) else None


def hop_nhat_re(raw, trich):
    """Kênh đặc của R+E: hai biểu diễn có trọng số bằng nhau sau chuẩn hóa."""
    return tong_huu_han([minmax(raw), minmax(trich)], [0.5, 0.5])


def ket_hop(dac, bm25):
    """Công thức kết hợp cuối: 0.7 kênh đặc + 0.3 BM25 sau chuẩn hóa min-max."""
    return tong_huu_han([minmax(dac), minmax(bm25)], [0.7, 0.3])


def xep_hang(diem, k=100):
    return np.argsort(-diem, kind="stable")[:k]
