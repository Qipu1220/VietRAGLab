"""Kiểm thử chương trình minh họa qua API và đối chiếu với kết quả đã lưu của đợt chính.

Chạy: uv run python kiem_tra.py            đầy đủ: 9041 truy vấn × 4 phương pháp (vài phút)
      uv run python kiem_tra.py --nhanh    chỉ kiểm thử chức năng, không ghi tệp kết quả
Cần cache/ của mười bộ. Tự khởi động máy chủ ở cổng trống. Thoát với mã 1 nếu có phép thử không đạt.
Đầu ra: ket_qua_kiem_tra.json và bảng LaTeX Tables/tab_demo_repro.tex
"""
import json
import os
import platform
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import loi
import may_chu

TABLES = os.path.join(loi.HERE, "..", "analysis", "Tables")
CO_RE = all(loi.DoanTrich.co(b) for b in loi.TEP)  # đoạn trích không được phát hành; thiếu thì bỏ các phép thử R+E
PP = [p for p, (_, c) in may_chu.TRUC_TIEP.items() if c and (CO_RE or p != "re")]  # có bảng xếp hạng đã lưu để đối chiếu
LECH_MRR = 0.05   # điểm phần trăm, ngưỡng đạt của phép đối chiếu
KET_QUA = []


def dat(ten, dung, chi_tiet=""):
    KET_QUA.append({"ten": ten, "dat": bool(dung), "chi_tiet": chi_tiet})
    print("ĐẠT      " if dung else "KHÔNG ĐẠT", ten, chi_tiet, flush=True)


def goi(cong, than):
    du_lieu = than if isinstance(than, bytes) else json.dumps(than).encode()
    y = urllib.request.Request(f"http://127.0.0.1:{cong}/api/tim", du_lieu)
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(y, timeout=60) as r:
            return r.status, json.load(r), 1000 * (time.perf_counter() - t)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e), 1000 * (time.perf_counter() - t)


def tai_hien(c, dv):
    """Gửi từng truy vấn của mẫu đánh giá qua API, so với tệp dự đoán của đợt chính."""
    ra = {}
    for bo in loi.TEP:
        kho = dv.kho(bo)
        luu = {p: loi.du_doan(dv.runs[bo, may_chu.TRUC_TIEP[p][1]]) for p in PP}
        dem = {p: dict(top1=0, top10=0, trung10=0, mrr=0.0, mrr_luu=0.0) for p in PP}
        for i, g in kho.goc.items():
            m, r, _ = goi(c, {"bo": bo, "truy_van": g["input"], "ma_truy_van": i, "phuong_phap": PP})
            if m != 200 or r["ma_truy_van"] != i:
                raise SystemExit(f"{bo}/{i}: API trả mã {m}, {r.get('loi')}")
            for k in r["ket_qua"]:
                ds, p, t = [x["ma"] for x in k["danh_sach"]], luu[k["id"]][i], dem[k["id"]]
                t["top1"] += ds[0] == p["pred"][0]
                t["top10"] += ds == p["pred"][:10]
                t["trung10"] += len(set(ds) & set(p["pred"][:10])) / 10
                t["mrr"] += loi.rr10(ds, p["gold"])
                t["mrr_luu"] += loi.rr10(p["pred"], p["gold"])
        n = len(kho.goc)
        ra[bo] = {"n": n, "tai_lieu": len(kho.ma), "doan_trich": len(kho.trich["re"].vb) if CO_RE else None,
                  **{p: {x: 100 * v / n for x, v in t.items()} for p, t in dem.items()}}
        lech = {p: abs(ra[bo][p]["mrr"] - ra[bo][p]["mrr_luu"]) for p in PP}
        dat(f"đối chiếu {bo}", max(lech.values()) <= LECH_MRR,
            f"{n} truy vấn, lệch MRR@10 lớn nhất {max(lech.values()):.3f} điểm")
    return ra


def tai_hien_rc(c, dv):
    """R+C không có trong đợt chính: so RR@10 từng truy vấn với ket_qua_bo_sung.json."""
    with open(os.path.join(loi.HERE, "ket_qua_bo_sung.json"), encoding="utf-8") as f:
        kq = json.load(f)
    ra = {}
    for bo in loi.TEP:
        kho, luu = dv.kho(bo), {x["id"]: x["RC"] for x in kq[bo]["tap"]["cu"]}
        tong = 0.0
        for i, g in kho.goc.items():
            _, r, _ = goi(c, {"bo": bo, "truy_van": g["input"], "ma_truy_van": i, "phuong_phap": ["rc"]})
            tong += loi.rr10([x["ma"] for x in r["ket_qua"][0]["danh_sach"]], g["gold"])
        ra[bo] = {"mrr": 100 * tong / len(kho.goc), "mrr_luu": 100 * sum(luu.values()) / len(luu)}
    lech = max(abs(v["mrr"] - v["mrr_luu"]) for v in ra.values())
    dat("đối chiếu R+C với ket_qua_bo_sung.json", lech <= LECH_MRR, f"lệch MRR@10 lớn nhất {lech:.3f} điểm")
    return ra


def chuc_nang(c, dv):
    """F1-F3, truy vấn trùng văn bản và đầu vào ngoài dự kiến."""
    q = dv.kho("CSConDa").goc["1595"]["input"]
    _, r, _ = goi(c, {"bo": "CSConDa", "truy_van": q, "phuong_phap": ["e5-bm25"] + ["re"] * CO_RE + ["luu-day-du"]})
    vi_du = [{"ten": k["ten"], "nguon": k["nguon"], "top3": [d["ma"] for d in k["danh_sach"][:3]],
              "hang_nhan": k["hang_nhan"]} for k in r["ket_qua"]]
    dat("F1-F3: truy vấn 1595", [k["hang_nhan"] for k in vi_du] == [9] + [1] * (len(vi_du) - 1)
        and vi_du[0]["top3"] == ["doc-005140", "doc-003480", "doc-003418"]
        and all(k["top3"] == ["doc-001595", "doc-003480", "doc-008090"] for k in vi_du[1:]),
        "hạng của tài liệu có nhãn: " + ", ".join(str(k["hang_nhan"]) for k in vi_du))
    m, r, _ = goi(c, {"bo": "CSConDa", "truy_van": "cách đổi mật khẩu", "phuong_phap": PP})
    dat(f"truy vấn mới: {len(PP)} phương pháp trực tiếp", m == 200 and r["ma_truy_van"] is None
        and all(len(k["danh_sach"]) == 10 and k["ms"] is not None for k in r["ket_qua"])
        and (not CO_RE or all(d["doan_trich"] for d in r["ket_qua"][3]["danh_sach"])))

    m, r, _ = goi(c, {"bo": "CSConDa", "truy_van": "cách đổi mật khẩu", "phuong_phap": ["rc"]})
    dat("truy vấn mới: R+C", m == 200 and len(r["ket_qua"][0]["danh_sach"]) == 10
        and all(d["doan_trich"] and d["doan_trich"].split()[0] in d["van_ban"] for d in r["ket_qua"][0]["danh_sach"]))

    # Mỗi mã trong nhóm trùng văn bản phải nhận đúng nhãn và đúng hạng đã lưu của chính nó.
    nhom = sai = so_ma = 0
    for bo in loi.TEP:
        kho = dv.kho(bo)
        for vb, ids in kho.theo_van_ban.items():
            if kho.tra_ma(vb, None)[0] is not None:
                continue
            nhom, so_ma = nhom + 1, so_ma + len(ids)
            m, r, _ = goi(c, {"bo": bo, "truy_van": vb, "phuong_phap": ["bm25", "luu-day-du"]})
            sai += not (m == 200 and r["ma_truy_van"] is None and not r["nhan"]
                        and [x["id"] for x in r["ma_trung"]] == ids and not r["ket_qua"][1]["danh_sach"])
            for i in ids:
                m, r, _ = goi(c, {"bo": bo, "truy_van": vb, "ma_truy_van": i, "phuong_phap": ["luu-day-du"]})
                p = kho.luu["luu-day-du"][i]
                hang = next((h for h, x in enumerate(p["pred"], 1) if x in p["gold"]), None)
                sai += not (m == 200 and r["nhan"] == p["gold"] and r["ket_qua"][0]["hang_nhan"] == hang)
    dat("truy vấn trùng văn bản, khác nhãn", nhom > 0 and sai == 0, f"{nhom} nhóm, {so_ma} mã, {sai} sai")

    cs = {"bo": "CSConDa", "truy_van": "cách đổi mật khẩu", "phuong_phap": ["bm25"]}
    tu_choi = {
        "truy vấn rỗng": {**cs, "truy_van": "   "}, "quá 2000 ký tự": {**cs, "truy_van": "a" * 2001},
        "truy vấn không phải chuỗi": {**cs, "truy_van": 5}, "bộ không tồn tại": {**cs, "bo": "../x"},
        "bộ sai kiểu": {**cs, "bo": ["CSConDa"]},
        "phương pháp sai": {**cs, "phuong_phap": ["x"]}, "phương pháp sai kiểu": {**cs, "phuong_phap": [["bm25"]]},
        "không có phương pháp": {**cs, "phuong_phap": []}, "thiếu trường": {"bo": "CSConDa"},
        "k không phải số": {**cs, "k": "abc"}, "k ngoài khoảng": {**cs, "k": 0},
        "mã không khớp nội dung": {**cs, "ma_truy_van": "1595"}, "mã sai kiểu": {**cs, "ma_truy_van": 1595},
        "JSON hỏng": b"{", "không phải đối tượng": [1], "không phải UTF-8": b"\xff\xfe{",
    }
    bien = {}
    for t, y in tu_choi.items():
        m, r, _ = goi(c, y)
        bien[t] = [m, r.get("loi")]
        dat("từ chối: " + t, m == 400 and r.get("loi"), f"{m} {r.get('loi')}")
    m, r, _ = goi(c, {**cs, "truy_van": "🙂 ???", "phuong_phap": ["bm25", "rc"]})
    dat("chỉ có ký hiệu", m == 200 and all(k["canh_bao"] and k["danh_sach"] for k in r["ket_qua"]), r["ket_qua"][0]["canh_bao"])
    m, r, _ = goi(c, {**cs, "phuong_phap": ["rc", "luu-day-du"]})
    dat("truy vấn mới, cấu hình đã lưu", m == 200 and r["ket_qua"][0]["danh_sach"] and not r["ket_qua"][1]["danh_sach"]
        and r["ket_qua"][1]["canh_bao"], r["ket_qua"][1]["canh_bao"])
    m, r, _ = goi(c, {"bo": "ALQAC", "truy_van": "công thức nấu phở bò", "phuong_phap": ["rc"]})
    dat("ngoài phạm vi (giới hạn đã biết: vẫn trả danh sách)", m == 200 and len(r["ket_qua"][0]["danh_sach"]) == 10)
    return vi_du, bien


def thoi_gian(c, dv):
    """Thời gian đầu cuối qua API: 100 truy vấn đầu của mỗi bộ, tuần tự, sau khi đã nạp kho."""
    ra = {}
    for bo in loi.TEP:
        ra[bo] = {}
        for p in [x for x in ("e5-bm25", "re") if x in PP]:
            t = sorted(goi(c, {"bo": bo, "truy_van": x["input"], "ma_truy_van": i, "phuong_phap": [p]})[2]
                       for i, x in list(dv.kho(bo).goc.items())[:100])
            ra[bo][p] = {"trung_vi": statistics.median(t), "p95": t[94]}
    return ra


def ghi_bang(ra):
    dong = []
    for bo, v in ra["tai_hien"].items():
        tg = ra["thoi_gian_ms"][bo]
        o = [bo, f"{v['bm25']['top10']:.1f}", f"{v['bm25']['mrr']:.2f} / {v['bm25']['mrr_luu']:.2f}"]
        for p in ("e5", "e5-bm25", "re"):
            o += [f"{v[p]['top1']:.1f}", f"{v[p]['mrr']:.2f} / {v[p]['mrr_luu']:.2f}"]
            if p in tg:
                o.append(f"{tg[p]['trung_vi']:.0f} / {tg[p]['p95']:.0f}")
        dong.append(" & ".join(o) + r" \\")
    with open(os.path.join(TABLES, "tab_demo_repro.tex"), "w", encoding="utf-8") as f:
        f.write("% Tệp sinh tự động bởi demo/kiem_tra.py -- không sửa tay.\n" + r"""\begin{table}[t]
\centering
\caption[Đối chiếu chương trình minh họa với thứ hạng đã lưu của đợt chính]{Đối chiếu chương trình minh họa với thứ hạng đã lưu của đợt chính, mọi truy vấn gửi qua API. ``Mười đầu'': tỷ lệ (\%) truy vấn có mười mã đầu trùng cả thứ tự; ``Hạng 1'': tỷ lệ (\%) truy vấn trùng mã ở hạng 1; MRR@10 (\%) ghi theo dạng chương trình / đã lưu; ms: thời gian phản hồi qua API, trung vị / phân vị 95 trên 100 truy vấn.}
\label{tab:demorepro}
\footnotesize
\setlength{\tabcolsep}{4pt}
\begin{adjustbox}{max width=\textwidth}
\begin{tabular}{l|cc|cc|ccc|ccc}
\hline
 & \multicolumn{2}{c|}{\textbf{BM25}} & \multicolumn{2}{c|}{\textbf{E5}} & \multicolumn{3}{c|}{\textbf{E5+BM25}} & \multicolumn{3}{c}{\textbf{E5+BM25 với $R{+}E$}} \\
\textbf{Bộ dữ liệu} & Mười đầu & MRR@10 & Hạng 1 & MRR@10 & Hạng 1 & MRR@10 & ms & Hạng 1 & MRR@10 & ms \\
\hline
""" + "\n".join(dong) + "\n\\hline\n\\end{tabular}\n\\end{adjustbox}\n\\end{table}\n")


def main():
    nhanh = "--nhanh" in sys.argv[1:]
    dv = may_chu.DichVu()
    dv.ma_hoa("khởi động")
    sv = ThreadingHTTPServer(("127.0.0.1", 0), may_chu.tao_xu_ly(dv))
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    c = sv.server_address[1]
    ra = {"moi_truong": {"may": platform.platform(), "cpu": platform.machine(), "python": platform.python_version(),
                         "thiet_bi_e5": str(dv.mo_hinh.device)}}
    ra["truy_van_1595"], ra["tu_choi"] = chuc_nang(c, dv)
    if not nhanh:
        ra["thoi_gian_ms"] = thoi_gian(c, dv)
        ra["tai_hien"] = tai_hien(c, dv)
        ra["tai_hien_rc"] = tai_hien_rc(c, dv)
    sv.shutdown()
    hong = [k["ten"] for k in KET_QUA if not k["dat"]]
    print(f"\n{len(KET_QUA) - len(hong)}/{len(KET_QUA)} phép thử đạt.")
    if not nhanh:
        ra["phep_thu"] = KET_QUA
        with open(os.path.join(loi.HERE, "ket_qua_kiem_tra.json"), "w", encoding="utf-8") as f:
            json.dump(ra, f, ensure_ascii=False, indent=1)
        if CO_RE and os.path.isdir(TABLES):
            ghi_bang(ra)
    sys.exit(bool(hong))


if __name__ == "__main__":
    main()
