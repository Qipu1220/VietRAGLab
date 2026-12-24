#!/usr/bin/env python3
"""Tables of the supplementary experiments, from demo/results_supplementary.json, and of part C
(unaccented R+C, cost), from demo/results_chunks.json. Protocol: demo/SUPPLEMENTARY_PROTOCOL.md.

Usage: python3 -I analysis/gen_supplementary.py
Captions are Vietnamese because the tables are part of a Vietnamese thesis.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stats_utils as su  # noqa: E402

VARIANTS = ("R", "RC", "RE")


def load(name):
    with open(os.path.join(HERE, "..", "demo", name), encoding="utf-8") as f:
        return json.load(f)


SUPPLEMENTARY, CHUNKS = load("results_supplementary.json"), load("results_chunks.json")


def compare(records_by_dataset, pairs):
    """Means, differences with confidence intervals, and Holm-adjusted p of the pairs (x minus y)."""
    out = {}
    for d, records in records_by_dataset.items():
        queries = {r["id"]: r for r in records}
        clusters = su.query_clusters({i: {"gold": [str(x) for x in r["gold"]], "input": r["q"]} for i, r in queries.items()})
        out[d] = dict(n=len(queries), clusters=len(clusters),
                      mean={v: 100 * sum(r[v] for r in queries.values()) / len(queries) for v in VARIANTS},
                      diff={f"{x}-{y}": list(su.bootstrap({i: r[x] - r[y] for i, r in queries.items()}, clusters))
                            for x, y in pairs})
    for x, y in pairs:
        for d, p in zip(out, su.holm([out[d]["diff"][f"{x}-{y}"][3] for d in out])):
            out[d]["diff"][f"{x}-{y}"].append(p)
    return out


def interval(s):
    text = f"{s[0]:+.2f} [{s[1]:.2f}, {s[2]:.2f}]"
    return text + ("$^{\\dagger}$" if s[4] < .05 else "")


def row(d, v, pairs, prefix=""):
    cells = [f"{v['mean'][k]:.2f}" for k in VARIANTS] + [interval(v["diff"][p]) for p in pairs]
    return f"{d} & {prefix}" + " & ".join(cells) + " \\\\"


CI_NOTE = "CI biên 95\\% bootstrap theo cụm (10\\,000 lượt). $\\dagger$: $p<0.05$ sau hiệu chỉnh Holm trên các bộ trong cột."


def main():
    sets = {name: {d: SUPPLEMENTARY[d]["sets"][name] for d in su.DS if name in SUPPLEMENTARY[d]["sets"]}
            for name in ("main", "unseen")}
    main_set = compare(sets["main"], [("RC", "R"), ("RE", "RC")])
    unseen = compare(sets["unseen"], [("RE", "R"), ("RE", "RC"), ("RC", "R")])
    unaccented = compare({d: CHUNKS[d]["unaccented"] for d in su.DS}, [("RC", "R"), ("RE", "RC")])
    cost = {d: {k: v for k, v in CHUNKS[d].items() if k != "unaccented"} for d in su.DS}
    with open(os.path.join(su.OUT, "check_supplementary.json"), "w", encoding="utf-8") as f:
        json.dump({"main": main_set, "unseen": unseen, "unaccented": unaccented, "cost": cost,
                   "units": {d: {k: v for k, v in SUPPLEMENTARY[d].items() if k != "sets"} for d in su.DS}},
                  f, ensure_ascii=False, indent=1)

    header = "\\textbf{Bộ dữ liệu} & $R$ & $R{+}C$ & $R{+}E$ & $R{+}C$ \\textbf{trừ} $R$ & $R{+}E$ \\textbf{trừ} $R{+}C$"
    su.write("tab_chunk.tex",
             "Đối chứng chia đoạn trên truy vấn của đợt chính (E5+BM25, MRR@10, \\%). $R{+}C$: văn bản gốc và các đoạn cắt từ chính văn bản gốc, "
             "gộp đến độ dài trung bình của đoạn trích. Hai cột cuối là chênh lệch (điểm phần trăm), " + CI_NOTE,
             "tab:chunk", "lccccc", header, [row(d, v, ("RC-R", "RE-RC")) for d, v in main_set.items()])
    su.write("tab_unseen.tex",
             "Kết quả trên truy vấn chưa quan sát, kho giữ nguyên (E5+BM25, MRR@10, \\%). $N$: số truy vấn. Ba cột cuối là chênh lệch (điểm phần trăm), "
             + CI_NOTE + " Cột $R{+}C$ trừ $R$ được tính thêm sau khi xem kết quả, không thuộc giao thức.",
             "tab:unseen", "lrcccccc",
             "\\textbf{Bộ dữ liệu} & $N$ & $R$ & $R{+}C$ & $R{+}E$ & $R{+}E$ \\textbf{trừ} $R$ & $R{+}E$ \\textbf{trừ} $R{+}C$ & $R{+}C$ \\textbf{trừ} $R$",
             [row(d, v, ("RE-R", "RE-RC", "RC-R"), f"{v['n']} & ") for d, v in unseen.items()])
    su.write("tab_chunk_unacc.tex",
             "Đối chứng chia đoạn với truy vấn bỏ dấu, kho giữ nguyên (E5+BM25, MRR@10, \\%). Hai cột cuối là chênh lệch (điểm phần trăm), " + CI_NOTE,
             "tab:chunkunacc", "lccccc", header, [row(d, v, ("RC-R", "RE-RC")) for d, v in unaccented.items()])
    su.write("tab_chunk_cost.tex",
             "Chi phí của phương án chia đoạn và đoạn trích với E5 trên máy Apple M4. MB $=10^6$ byte véc-tơ float32; ``Mã hóa $C$'': thời gian mã hóa mọi đoạn cắt; ba cột cuối: trung vị thời gian mỗi truy vấn (mili giây) trên 100 truy vấn.",
             "tab:chunkcost", "lrrrrrrrrr",
             "\\textbf{Bộ dữ liệu} & \\textbf{Đoạn $C$} & \\textbf{Bản ghi $E$} & \\textbf{MB $R$} & \\textbf{MB $C$} & \\textbf{MB $E$} & \\textbf{Mã hóa $C$ (giây)} & \\textbf{$R$} & \\textbf{$R{+}C$} & \\textbf{$R{+}E$}",
             [f"{d} & {v['n_units']['C']} & {v['n_units']['E']} & " + " & ".join(f"{v['MB'][k]:.1f}" for k in "RCE")
              + f" & {v['encode_seconds_C']:.0f} & " + " & ".join(f"{v['ms'][k]['p50']:.1f}" for k in VARIANTS) + " \\\\"
              for d, v in cost.items()])


if __name__ == "__main__":
    main()
