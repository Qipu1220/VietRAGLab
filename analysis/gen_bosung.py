#!/usr/bin/env python3
"""Bảng của hai thực nghiệm bổ sung, từ demo/ket_qua_bo_sung.json,
và của phần C (R+C không dấu, chi phí), từ demo/ket_qua_rc.json. Giao thức: demo/GIAO_THUC_BO_SUNG.md.

Chạy: python3 -I analysis/gen_bosung.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import thong_ke as g  # noqa: E402

KQ = json.load(open(os.path.join(HERE, "..", "demo", "ket_qua_bo_sung.json"), encoding="utf-8"))
RC = json.load(open(os.path.join(HERE, "..", "demo", "ket_qua_rc.json"), encoding="utf-8"))
for d in g.DS:
    KQ[d]["tap"]["khong_dau"] = RC[d]["khong_dau"]


def so(tap, cap):
    """Trung bình, chênh lệch và CI, p Holm của các phép (tên, x trừ y) trên mọi bộ có tập này."""
    ra = {}
    for d in g.DS:
        if tap not in KQ[d]["tap"]:
            continue
        P = {r["id"]: r for r in KQ[d]["tap"][tap]}
        nh = g.nhom({i: {"gold": [str(x) for x in r["gold"]], "input": r["q"]} for i, r in P.items()})
        ra[d] = dict(n=len(P), nhom=len(nh), tb={k: 100 * sum(r[k] for r in P.values()) / len(P) for k in ("R", "RC", "RE")},
                     ss={f"{x}-{y}": list(g.bootstrap({i: r[x] - r[y] for i, r in P.items()}, nh)) for x, y in cap})
    for x, y in cap:
        for d, p in zip(ra, g.holm([ra[d]["ss"][f"{x}-{y}"][3] for d in ra])):
            ra[d]["ss"][f"{x}-{y}"].append(p)
    return ra


def o(s):
    t = f"{s[0]:+.2f} [{s[1]:.2f}, {s[2]:.2f}]"
    return t + ("$^{\\dagger}$" if s[4] < .05 else "")


cu, moi = so("cu", [("RC", "R"), ("RE", "RC")]), so("moi", [("RE", "R"), ("RE", "RC"), ("RC", "R")])
kd = so("khong_dau", [("RC", "R"), ("RE", "RC")])
chi_phi = {d: {k: v for k, v in RC[d].items() if k != "khong_dau"} for d in g.DS}
json.dump({"cu": cu, "moi": moi, "khong_dau": kd, "chi_phi": chi_phi, "doan": {d: {k: v for k, v in KQ[d].items() if k != "tap"} for d in g.DS}},
          open(os.path.join(g.OUT, "check_bosung.json"), "w"), ensure_ascii=False, indent=1)
CHU = "CI biên 95\\% bootstrap theo cụm (10\\,000 lượt). $\\dagger$: $p<0.05$ sau hiệu chỉnh Holm trên các bộ trong cột."
if __name__ == "__main__":
    g.write("tab_chunk.tex", "Đối chứng chia đoạn trên truy vấn của đợt chính (E5+BM25, MRR@10, \\%). $R{+}C$: văn bản gốc và các đoạn cắt từ chính văn bản gốc, "
            "gộp đến độ dài trung bình của đoạn trích. Hai cột cuối là chênh lệch (điểm phần trăm), " + CHU, "tab:chunk", "lccccc",
            "\\textbf{Bộ dữ liệu} & $R$ & $R{+}C$ & $R{+}E$ & $R{+}C$ \\textbf{trừ} $R$ & $R{+}E$ \\textbf{trừ} $R{+}C$",
            [f"{d} & " + " & ".join(f"{v['tb'][k]:.2f}" for k in ("R", "RC", "RE")) + f" & {o(v['ss']['RC-R'])} & {o(v['ss']['RE-RC'])} \\\\" for d, v in cu.items()])
    g.write("tab_unseen.tex", "Kết quả trên truy vấn chưa quan sát, kho giữ nguyên (E5+BM25, MRR@10, \\%). $N$: số truy vấn. Ba cột cuối là chênh lệch (điểm phần trăm), " + CHU + " Cột $R{+}C$ trừ $R$ được tính thêm sau khi xem kết quả, không thuộc giao thức.",
            "tab:unseen", "lrcccccc",
            "\\textbf{Bộ dữ liệu} & $N$ & $R$ & $R{+}C$ & $R{+}E$ & $R{+}E$ \\textbf{trừ} $R$ & $R{+}E$ \\textbf{trừ} $R{+}C$ & $R{+}C$ \\textbf{trừ} $R$",
            [f"{d} & {v['n']} & " + " & ".join(f"{v['tb'][k]:.2f}" for k in ("R", "RC", "RE")) + f" & {o(v['ss']['RE-R'])} & {o(v['ss']['RE-RC'])} & {o(v['ss']['RC-R'])} \\\\" for d, v in moi.items()])
    g.write("tab_chunk_unacc.tex", "Đối chứng chia đoạn với truy vấn bỏ dấu, kho giữ nguyên (E5+BM25, MRR@10, \\%). Hai cột cuối là chênh lệch (điểm phần trăm), " + CHU,
            "tab:chunkunacc", "lccccc",
            "\\textbf{Bộ dữ liệu} & $R$ & $R{+}C$ & $R{+}E$ & $R{+}C$ \\textbf{trừ} $R$ & $R{+}E$ \\textbf{trừ} $R{+}C$",
            [f"{d} & " + " & ".join(f"{v['tb'][k]:.2f}" for k in ("R", "RC", "RE")) + f" & {o(v['ss']['RC-R'])} & {o(v['ss']['RE-RC'])} \\\\" for d, v in kd.items()])
    g.write("tab_chunk_cost.tex", "Chi phí của phương án chia đoạn và đoạn trích với E5 trên máy Apple M4. MB $=10^6$ byte véc-tơ float32; ``Mã hóa $C$'': thời gian mã hóa mọi đoạn cắt; ba cột cuối: trung vị thời gian mỗi truy vấn (mili giây) trên 100 truy vấn.",
            "tab:chunkcost", "lrrrrrrrrr",
            "\\textbf{Bộ dữ liệu} & \\textbf{Đoạn $C$} & \\textbf{Bản ghi $E$} & \\textbf{MB $R$} & \\textbf{MB $C$} & \\textbf{MB $E$} & \\textbf{Mã hóa $C$ (giây)} & \\textbf{$R$} & \\textbf{$R{+}C$} & \\textbf{$R{+}E$}",
            [f"{d} & {v['so_doan']['C']} & {v['so_doan']['E']} & " + " & ".join(f"{v['MB'][k]:.1f}" for k in "RCE") + f" & {v['giay_ma_hoa_C']:.0f} & " + " & ".join(f"{v['ms'][k]['p50']:.1f}" for k in ("R", "RC", "RE")) + " \\\\" for d, v in chi_phi.items()])
