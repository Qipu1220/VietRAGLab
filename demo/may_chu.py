"""Máy chủ của chương trình minh họa (thư viện chuẩn + E5 cục bộ).

Chạy: uv run python may_chu.py [cổng]     rồi mở http://127.0.0.1:8017
API:  GET  /api/bo                       danh sách bộ dữ liệu và phương pháp
      GET  /api/mau?bo=..&tim=..         truy vấn mẫu
      POST /api/tim {bo, truy_van, phuong_phap: [a, b], k, ma_truy_van?}
"""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import numpy as np

import loi
from bm25 import BM25

MAX_KY_TU = 2000
# phương pháp: (tên hiển thị, cấu hình tương ứng trong đợt thực nghiệm chính)
TRUC_TIEP = {
    "bm25": ("BM25", "p1-bm25"),
    "e5": ("E5", "p1-e5-dense"),
    "e5-bm25": ("E5+BM25", "p1-e5-bm25"),
    "re": ("E5+BM25 với R+E (thêm đoạn trích)", "p3-e5-raw-extraction-original-bm25"),
    "rc": ("E5+BM25 với R+C (thêm đoạn cắt)", None),  # không thuộc đợt chính, xem bo_sung.py
}
# phương pháp có đơn vị ngắn: thư mục trong cache/
DON_VI = {"re": "doan_trich", "rc": "chia_doan"}
DA_LUU = {
    "luu-q": ("E5+BM25+Q (viết lại truy vấn)", "p2-e5-raw-reformulated-bm25"),
    "luu-day-du": ("Cấu hình đề xuất Q+R+E+A+M", loi.FULL),
}


class LoiDauVao(ValueError):
    pass


def mrr_bo_sung(bo):
    """MRR@10 của R+C trên truy vấn đợt chính, từ ket_qua_bo_sung.json."""
    with open(os.path.join(loi.HERE, "ket_qua_bo_sung.json"), encoding="utf-8") as f:
        ds = json.load(f)[bo]["tap"]["cu"]
    return 100 * sum(x["RC"] for x in ds) / len(ds)


class KhoBo:
    """Kho và chỉ mục của một bộ dữ liệu, nạp khi được gọi lần đầu."""

    def __init__(self, bo, runs):
        z = np.load(os.path.join(loi.CACHE, bo + ".npz"), allow_pickle=True)
        self.D, self.ma, self.vb = z["D"], z["ma"].tolist(), z["vb"].tolist()
        self.bm = BM25([loi.tach_tu(x) for x in self.vb])
        self.vi_tri = {m: i for i, m in enumerate(self.ma)}
        self.trich = {k: loi.DoanTrich(bo, self.ma, t) for k, t in DON_VI.items() if loi.DoanTrich.co(bo, t)}
        self.luu, self.mrr = {}, {}
        for k, (_, c) in {**TRUC_TIEP, **DA_LUU}.items():
            if c is None:
                self.mrr[k] = mrr_bo_sung(bo)
                continue
            p = loi.du_doan(runs[bo, c])
            self.mrr[k] = 100 * sum(loi.rr10(x["pred"], x["gold"]) for x in p.values()) / len(p)
            if k in DA_LUU:
                self.luu[k] = p
            if k == "bm25":
                self.goc = p
        # Nhiều mã truy vấn có thể trùng văn bản nhưng khác nhãn, nên giữ mọi mã.
        self.theo_van_ban = {}
        for i, p in self.goc.items():
            self.theo_van_ban.setdefault(p["input"].strip(), []).append(i)

    def tra_ma(self, q, ma):
        """Trả về (mã truy vấn hoặc None, các mã cùng văn bản nhưng khác nhãn)."""
        if ma is not None:
            if ma not in self.goc or self.goc[ma]["input"].strip() != q:
                raise LoiDauVao("Mã truy vấn không khớp với nội dung truy vấn.")
            return ma, []
        cung = self.theo_van_ban.get(q, [])
        if len({tuple(sorted(self.goc[i]["gold"])) for i in cung}) > 1:
            return None, cung
        return (cung[0] if cung else None), []


class DichVu:
    def __init__(self, mo_hinh=None):
        self.runs = loi.danh_sach_run()
        self.khos, self.mo_hinh = {}, mo_hinh
        self.khoa = threading.Lock()

    def bo(self):
        return [b for b in loi.TEP if os.path.exists(os.path.join(loi.CACHE, b + ".npz"))]

    def kho(self, bo):
        if bo not in self.bo():
            raise LoiDauVao("Bộ dữ liệu không tồn tại hoặc chưa lập chỉ mục.")
        with self.khoa:
            if bo not in self.khos:
                self.khos[bo] = KhoBo(bo, self.runs)
        return self.khos[bo]

    def ma_hoa(self, q):
        with self.khoa:
            if self.mo_hinh is None:
                import build_index
                self.mo_hinh = build_index.load_e5()
            return self.mo_hinh.encode(["query: " + q], normalize_embeddings=True,
                                       convert_to_numpy=True, show_progress_bar=False)[0]

    def mau(self, bo, tim="", n=30):
        tim = tim.strip().lower()
        return [{"id": i, "truy_van": p["input"]} for i, p in self.kho(bo).goc.items()
                if tim in p["input"].lower() or tim == i.lower()][:n]

    def tim(self, bo, truy_van, phuong_phap, k=10, ma_truy_van=None):
        if not isinstance(truy_van, str) or not truy_van.strip():
            raise LoiDauVao("Hãy nhập truy vấn.")
        if len(truy_van) > MAX_KY_TU:
            raise LoiDauVao(f"Truy vấn dài quá {MAX_KY_TU} ký tự.")
        if not isinstance(phuong_phap, list) or not 1 <= len(phuong_phap) <= 4:
            raise LoiDauVao("Chọn từ một đến bốn phương pháp.")
        if any(not isinstance(p, str) or p not in {**TRUC_TIEP, **DA_LUU} for p in phuong_phap):
            raise LoiDauVao("Phương pháp không hợp lệ.")
        if isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= 100:
            raise LoiDauVao("Số kết quả k phải là số nguyên từ 1 đến 100.")
        if ma_truy_van is not None and not isinstance(ma_truy_van, str):
            raise LoiDauVao("Mã truy vấn phải là chuỗi.")
        kho, q = self.kho(bo), truy_van.strip()
        qid, trung = kho.tra_ma(q, ma_truy_van)
        nhan = kho.goc[qid]["gold"] if qid else []
        t0 = time.perf_counter()
        v = self.ma_hoa(q) if any(p in TRUC_TIEP and p != "bm25" for p in phuong_phap) else None
        ms_ma_hoa = 1000 * (time.perf_counter() - t0)
        return {"bo": bo, "truy_van": q, "ma_truy_van": qid, "nhan": nhan, "so_tai_lieu": len(kho.ma),
                "ma_trung": [{"id": i, "nhan": kho.goc[i]["gold"]} for i in trung],
                "ket_qua": [self._truc_tiep(kho, q, v, ms_ma_hoa, nhan, p, k) if p in TRUC_TIEP
                            else self._da_luu(kho, qid, trung, nhan, p, k) for p in phuong_phap]}

    @staticmethod
    def _ra(kho, pp, nguon, ds, nhan, k, **them):
        """Kết quả chung của một phương pháp. ds: danh sách (mã, điểm) theo thứ hạng."""
        ten = {**TRUC_TIEP, **DA_LUU}[pp][0]
        return {"id": pp, "ten": ten, "nguon": nguon, "ms": None, "canh_bao": None, "truy_van_dung": None,
                "mrr_bo": round(kho.mrr[pp], 2),
                "hang_nhan": next((i for i, (m, _) in enumerate(ds, 1) if m in nhan), None),
                "danh_sach": [{"hang": i, "ma": m, "diem": s, "dung": m in nhan, "doan_trich": None,
                               "van_ban": kho.vb[kho.vi_tri[m]]} for i, (m, s) in enumerate(ds[:k], 1)], **them}

    def _truc_tiep(self, kho, q, v, ms_ma_hoa, nhan, pp, k):
        nguon = "tính trực tiếp"
        if pp in DON_VI and pp not in kho.trich:
            return self._ra(kho, pp, nguon, [], nhan, k, canh_bao=f"Chưa có dữ liệu của bộ này trong cache/{DON_VI[pp]}.")
        t0, canh_bao, doan = time.perf_counter(), None, None
        if pp != "e5":
            b = kho.bm.diem(loi.tach_tu(q))
            if not b.any():
                canh_bao = "Không từ nào của truy vấn xuất hiện trong kho, điểm BM25 bằng 0."
        if pp != "bm25":
            d = kho.D @ v
        if pp in DON_VI:
            trich, doan = kho.trich[pp].gom(v)
            d = loi.hop_nhat_re(d, trich)
        s = b if pp == "bm25" else d if pp == "e5" else loi.ket_hop(d, b)
        thu_tu = loi.xep_hang(s)
        ms = 1000 * (time.perf_counter() - t0) + (ms_ma_hoa if pp != "bm25" else 0)
        ra = self._ra(kho, pp, nguon, [(kho.ma[i], float(s[i])) for i in thu_tu], nhan, k,
                      ms=round(ms, 1), canh_bao=canh_bao, truy_van_dung=q)
        if doan is not None:
            for x in ra["danh_sach"]:
                x["doan_trich"] = kho.trich[pp].doan_tot_nhat(kho.vi_tri[x["ma"]], doan)
        return ra

    def _da_luu(self, kho, qid, trung, nhan, pp, k):
        nguon = "bảng xếp hạng đã lưu"
        if qid is None:
            return self._ra(kho, pp, nguon, [], nhan, k, canh_bao=(
                "Nhiều truy vấn mẫu có cùng nội dung này. Hãy chọn mã truy vấn." if trung else
                "Cấu hình này chỉ có kết quả cho truy vấn thuộc mẫu đánh giá."))
        p = kho.luu[pp][qid]
        return self._ra(kho, pp, nguon, [(m, None) for m in p["pred"]], nhan, k, truy_van_dung=p["input"])


def tao_xu_ly(dv):
    class XuLy(BaseHTTPRequestHandler):
        def _gui(self, ma, noi_dung, kieu="application/json; charset=utf-8"):
            b = noi_dung if isinstance(noi_dung, bytes) else json.dumps(noi_dung, ensure_ascii=False).encode()
            self.send_response(ma)
            self.send_header("Content-Type", kieu)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def _chay(self, ham):
            try:
                self._gui(200, ham())
            except (LoiDauVao, json.JSONDecodeError, UnicodeDecodeError, KeyError, TypeError) as e:
                self._gui(400, {"loi": str(e) if isinstance(e, LoiDauVao) else "Yêu cầu không hợp lệ."})

        def do_GET(self):
            u = urlparse(self.path)
            t = {k: v[0] for k, v in parse_qs(u.query).items()}
            if u.path == "/":
                with open(os.path.join(loi.HERE, "static", "index.html"), "rb") as f:
                    self._gui(200, f.read(), "text/html; charset=utf-8")
            elif u.path == "/api/bo":
                self._gui(200, {"bo": dv.bo(), "phuong_phap":
                                [{"id": i, "ten": n, "truc_tiep": True} for i, (n, _) in TRUC_TIEP.items()] +
                                [{"id": i, "ten": n, "truc_tiep": False} for i, (n, _) in DA_LUU.items()]})
            elif u.path == "/api/mau":
                self._chay(lambda: dv.mau(t["bo"], t.get("tim", "")))
            else:
                self._gui(404, {"loi": "Không tìm thấy."})

        def do_POST(self):
            if self.path != "/api/tim":
                return self._gui(404, {"loi": "Không tìm thấy."})
            n = int(self.headers.get("Content-Length") or 0)
            if n > 20000:
                return self._gui(413, {"loi": "Yêu cầu quá lớn."})
            than = self.rfile.read(n)

            def xu_ly():
                y = json.loads(than)
                if not isinstance(y, dict):
                    raise LoiDauVao("Yêu cầu phải là một đối tượng JSON.")
                return dv.tim(y["bo"], y["truy_van"], y["phuong_phap"], y.get("k", 10), y.get("ma_truy_van"))
            self._chay(xu_ly)

        def log_message(self, *a):
            pass
    return XuLy


if __name__ == "__main__":
    cong = int(sys.argv[1]) if len(sys.argv) > 1 else 8017
    dv = DichVu()
    dv.ma_hoa("khởi động")
    print(f"Đang chạy tại http://127.0.0.1:{cong} với {len(dv.bo())} bộ dữ liệu", flush=True)
    ThreadingHTTPServer(("127.0.0.1", cong), tao_xu_ly(dv)).serve_forever()
