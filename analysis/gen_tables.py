#!/usr/bin/env python3
"""Sinh bảng và hình của Chương 4 trực tiếp từ ThongTinKLTN/KetQua.

Chạy:  python3 -I gen_tables.py
Đầu ra: ../Tables/*.tex và ../Tables/check.json (số liệu dùng trong văn bản).
Chỉ dùng thư viện chuẩn.
"""
import collections
import csv
import glob
import json
import os
import re
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
K = os.environ.get("VIETRAGLAB_EXPORT", os.path.join(HERE, "..", "ThongTinKLTN", "KetQua"))
OUT = os.path.join(HERE, "Tables")
os.makedirs(OUT, exist_ok=True)

DS = ["CSConDa", "EduCoQA", "VlogQA", "ViRe4MRC", "ViRHE4QA",
      "ALQAC", "ZaloLegalQA", "ViNewsQA", "ViMedAQA", "UIT-ViQuAD"]
MODELS = ["e5", "openai", "aiteamvn", "jina"]
METRICS = ["Precision@1", "Recall@10", "MRR@10", "nDCG@10", "Recall@20"]
BASE = "p1-e5-bm25"


def combo(models=MODELS, reps=("raw", "extraction", "anchors"),
          q="reformulated", lex="bm25"):
    return "p3-" + "-".join(models) + "-" + "-".join(reps) + f"-{q}-{lex}"


FULL = combo()

audit = {x["run_id"]: x for x in json.load(open(os.path.join(K, "audit.json")))["runs"]}
runs = {}
for f in glob.glob(os.path.join(K, "runs", "*", "run.yaml")):
    r = json.load(open(f))
    runs[r["run_id"]] = r


def campaign(src):
    for c in ["v15-model-output", "pyvi-unaccented", "pyvi-accelerated",
              "pyvi-restored", "pyvi-uit"]:
        if c in src:
            return {"v15-model-output": "orig", "pyvi-unaccented": "unacc",
                    "pyvi-accelerated": "unacc", "pyvi-uit": "unacc",
                    "pyvi-restored": "restored"}[c]
    return None


index = {}
for rid, r in runs.items():
    c = campaign(audit[rid]["source"])
    if c and r["status"] == "final":
        key = (c, r["data"]["dataset"], r["description"].split(" / ")[1])
        assert key not in index, ("trùng run", key)
        index[key] = rid

used = collections.OrderedDict()


def metrics(rid):
    m = json.load(open(os.path.join(K, "runs", rid, "metrics.json")))
    return {k: v * 100 for k, v in list(m.values())[0].items()}


def get(c, d, cfg, metric="MRR@10"):
    rid = index.get((c, d, cfg))
    if rid is None:
        return None
    used[rid] = f"{c} / {d} / {cfg}"
    return metrics(rid)[metric]


def preds(rid):
    if rid not in used:  # mọi lượt được đọc dự đoán đều phải có trong used_runs.tsv
        c = campaign(audit[rid]["source"])
        used[rid] = f"{c} / {runs[rid]['data']['dataset']} / {runs[rid]['description'].split(' / ')[1]}"
    p = glob.glob(os.path.join(K, "runs", rid, "pred_*.jsonl"))[0]
    return {j["id"]: j for j in map(json.loads, open(p, encoding="utf-8"))}


def fmt(v, signed=False):
    if v is None:
        return "--"
    s = f"{v:+.2f}" if signed else f"{v:.2f}"
    if s in ("+0.00", "-0.00"):
        s = "0.00"
    return s


def bold_best(vals):
    nums = [v for v in vals if v is not None]
    best = max(nums) if nums else None
    return [("\\textbf{%s}" % fmt(v)) if v is not None and fmt(v) == fmt(best) else fmt(v)
            for v in vals]


NGAN = {
    "tab:failrate": "Tỷ lệ thất bại trong top 10 theo nhóm truy vấn",
    "tab:expansion": "Ảnh hưởng của các phép thay viết tắt",
    "tab:recovery": "Mức khớp của truy vấn sau khi khôi phục dấu",
    "tab:time": "Thời gian ước tính cho mỗi truy vấn trên CPU",
    "tab:rerank": "Ảnh hưởng của xếp hạng lại bằng Cohere trên 50 ứng viên đầu",
    "tab:seedsdev": "MRR@10 trên phần dev của ba lần chia",
    "tab:bestany": "Cấu hình có MRR@10 cao nhất của từng bộ dữ liệu (khám phá)",
}


def ngan(cap, nhan=""):
    """Chú thích ngắn cho Danh sách bảng: lấy từ NGAN, nếu không thì câu đầu khi đủ cặp ngoặc."""
    c = NGAN.get(nhan) or (cap[:cap.find(". ")] if ". " in cap else cap[:-1] if cap.endswith(".") else "")
    if not c or c.count("{") != c.count("}"):
        return ""
    return "[%s]" % c.replace("[", "(").replace("]", ")")


def tru(t):
    """Đổi dấu gạch nối trước số ngoài chế độ toán thành dấu trừ."""
    p = t.split("$")
    return "$".join(re.sub(r"(?<![\w.\-{])-(?=\d+\.\d)", "\x00", x) if k % 2 == 0 else x
                    for k, x in enumerate(p)).replace("\x00", "$-$")


def write(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write("% Tệp sinh tự động bởi scripts/gen_tables.py -- không sửa tay.\n" + text)


def table(name, caption, label, colspec, header, rows, size="\\footnotesize"):
    body = tru("\n".join(rows))
    write(name, f"""\\begin{{table}}[t]
\\centering
\\caption{ngan(caption, label)}{{{caption}}}
\\label{{{label}}}
{size}
\\setlength{{\\tabcolsep}}{{4pt}}
\\begin{{adjustbox}}{{max width=\\textwidth}}
\\begin{{tabular}}{{{colspec}}}
\\hline
{header} \\\\
\\hline
{body}
\\hline
\\end{{tabular}}
\\end{{adjustbox}}
\\end{{table}}
""")


check = {}

# ---------------------------------------------------------------- dữ liệu
stats = json.load(open(os.path.join(K, "data_stats.json")))["datasets"]
rows, short_share = [], []
for d in DS:
    rid = index[("orig", d, BASE)]
    corpus = runs[rid]["hyperparams"]["extra"]["dataset_identity"]["corpus_sha256"]
    P = preds(rid)
    lens = [len(unicodedata.normalize("NFKC", p["input"]).split()) for p in P.values()]
    nd = dl = None
    for split in stats[d].values():
        for key, e in split.items():
            if key.split("|")[0] == corpus and nd is None:
                nd, dl = e["n_documents"], e["document_length"]
    ng = collections.Counter(len(p["gold"]) for p in P.values())
    s = sum(x <= 5 for x in lens)
    lg = sum(x >= 13 for x in lens)
    check.setdefault("data", {})[d] = dict(nq=len(P), nd=nd, qmean=sum(lens) / len(lens),
                                           qmax=max(lens), dmean=dl and dl["mean"],
                                           dmax=dl and dl["max"], short=s, long=lg,
                                           ngold=dict(ng))
    rows.append(f"{d} & {len(P)} & {nd if nd else '--'} & {sum(lens)/len(lens):.2f} & {max(lens)} & "
                f"{fmt(dl and dl['mean'])} & {dl['max'] if dl else '--'} & {s} & {lg} \\\\")
    short_share.append((d, 100 * s / len(P), 100 * (len(P) - s - lg) / len(P), 100 * lg / len(P)))
table("tab_data.tex",
      "Thống kê dữ liệu đánh giá sau khi lấy mẫu. Độ dài tính bằng số đơn vị phân cách bởi khoảng trắng. "
      "``Ngắn'' là truy vấn có tối đa 5 đơn vị, ``dài'' là từ 13 đơn vị trở lên.",
      "tab:data", "lrrrrrrrr",
      "\\textbf{Bộ dữ liệu} & \\textbf{Truy vấn} & \\textbf{Tài liệu} & \\textbf{TV TB} & "
      "\\textbf{TV max} & \\textbf{TL TB} & \\textbf{TL max} & \\textbf{Ngắn} & \\textbf{Dài}", rows)

coords = lambda i: " ".join(f"({v[i]:.2f},{v[0]})" for v in short_share)
write("fig_querylen.tex", r"""\begin{figure}[htbp]
\centering
\begin{tikzpicture}
\begin{axis}[xbar stacked, width=0.82\textwidth, height=8.5cm, xmin=0, xmax=100,
  symbolic y coords={%s}, ytick=data, y dir=reverse, bar width=9pt,
  xlabel={Tỷ lệ truy vấn (\%%)}, tick label style={font=\footnotesize},
  legend style={at={(0.5,-0.2)}, anchor=north, legend columns=3, font=\footnotesize, /tikz/every even column/.append style={column sep=8pt}}]
\addplot coordinates {%s};
\addplot coordinates {%s};
\addplot coordinates {%s};
\legend{Ngắn ($\le 5$), Trung bình (6--12), Dài ($\ge 13$)}
\end{axis}
\end{tikzpicture}
\caption[Phân bố độ dài truy vấn gốc trên mười bộ dữ liệu]{Phân bố độ dài truy vấn gốc trên mười bộ dữ liệu.}
\label{fig:querylen}
\end{figure}
""" % (",".join(DS), coords(1), coords(2), coords(3)))

# ---------------------------------------------------------------- hệ thống cơ sở
bcfg = ["p1-bm25"] + [f"p1-{m}-dense" for m in MODELS] + [f"p1-{m}-bm25" for m in MODELS]
rows = []
for d in DS:
    vals = [get("orig", d, c) for c in bcfg]
    check.setdefault("baselines", {})[d] = dict(zip(bcfg, vals))
    rows.append(d + " & " + " & ".join(bold_best(vals)) + " \\\\")
table("tab_baselines.tex",
      "MRR@10 (\\%) của các hệ thống cơ sở với văn bản gốc và truy vấn gốc. In đậm: cao nhất trong hàng.",
      "tab:baselines", "l|c|cccc|cccc",
      " & & \\multicolumn{4}{c|}{\\textbf{Chỉ véc-tơ đặc}} & \\multicolumn{4}{c}{\\textbf{Kết hợp với BM25}} \\\\\n"
      "\\textbf{Bộ dữ liệu} & \\textbf{BM25} & \\textbf{E5} & \\textbf{OpenAI} & \\textbf{AITeamVN} & \\textbf{Jina} & "
      "\\textbf{E5} & \\textbf{OpenAI} & \\textbf{AITeamVN} & \\textbf{Jina}", rows)

# ---------------------------------------------------------------- can thiệp đơn lẻ
inter = [("$+Q$", "p2-e5-raw-reformulated-bm25"), ("$E$", "p2-e5-extraction-original-bm25"),
         ("$A$", "p2-e5-anchors-original-bm25"), ("$R{+}E$", combo(["e5"], ("raw", "extraction"), "original")),
         ("$M$", combo(reps=("raw",), q="original")), ("Đề xuất", FULL)]
# Dấu Holm (p < 0.05 trong họ 22 phép của từng bộ), chép từ Bảng 2 của bản thảo bài báo; thứ tự cột như inter.
HOLM = {"CSConDa": "110011", "EduCoQA": "011000", "VlogQA": "110110", "ViRe4MRC": "000101", "ViRHE4QA": "110101",
        "ALQAC": "000000", "ZaloLegalQA": "001010", "ViNewsQA": "011111", "ViMedAQA": "001000", "UIT-ViQuAD": "000100"}
rows = []
for d in DS:
    ref = get("orig", d, BASE)
    delta = [get("orig", d, c) - ref for _, c in inter]
    check.setdefault("interventions", {})[d] = [ref] + delta
    rows.append(f"{d} & {ref:.2f} & " + " & ".join(
        fmt(x, True) + ("$^{\\dagger}$" if h == "1" else "") for x, h in zip(delta, HOLM[d])) + " \\\\")
table("tab_interventions.tex",
      "MRR@10 của hệ thống tham chiếu E5+BM25 (\\%) và mức thay đổi (điểm phần trăm) khi áp dụng từng can thiệp. "
      "$Q$: viết lại truy vấn; $E$, $A$: thay văn bản gốc bằng đoạn trích hoặc câu hỏi neo; $R{+}E$: giữ cả văn bản gốc và đoạn trích; "
      "$M$: kết hợp bốn bộ mã hóa trên văn bản gốc; ``Đề xuất'': $Q{+}R{+}E{+}A{+}M$. "
      "$\\dagger$: $p<0.05$ sau hiệu chỉnh Holm trong họ 22 phép so sánh của từng bộ (theo bản thảo bài báo của nhóm).",
      "tab:interventions", "lc|cccccc",
      "\\textbf{Bộ dữ liệu} & \\textbf{E5+BM25} & " + " & ".join("\\textbf{%s}" % n for n, _ in inter), rows)

# ---------------------------------------------------------------- Q trên 4 encoder
rows = []
for d in DS:
    delta = [get("orig", d, f"p2-{m}-raw-reformulated-bm25") - get("orig", d, f"p1-{m}-bm25") for m in MODELS]
    check.setdefault("rewrite_enc", {})[d] = delta
    rows.append(d + " & " + " & ".join(fmt(x, True) for x in delta) + " \\\\")
table("tab_rewrite_enc.tex",
      "Thay đổi MRR@10 (điểm phần trăm) khi chỉ viết lại truy vấn, so với chính hệ thống kết hợp BM25 của từng bộ mã hóa.",
      "tab:rewriteenc", "lcccc",
      "\\textbf{Bộ dữ liệu} & \\textbf{E5} & \\textbf{OpenAI} & \\textbf{AITeamVN} & \\textbf{Jina}", rows)

# ---------------------------------------------------------------- phương pháp đề xuất
rows = []
for d in DS:
    a = [get("orig", d, BASE, m) for m in METRICS]
    b = [get("orig", d, FULL, m) for m in METRICS]
    check.setdefault("proposed", {})[d] = dict(base=dict(zip(METRICS, a)), full=dict(zip(METRICS, b)))
    pairs = [bold_best([x, y]) for x, y in zip(a, b)]
    rows.append(f"\\multirow{{2}}{{*}}{{{d}}} & E5+BM25 & " + " & ".join(p[0] for p in pairs) + " \\\\")
    rows.append(" & Đề xuất & " + " & ".join(p[1] for p in pairs) + " \\\\")
    rows.append("\\hline")
rows.pop()
table("tab_proposed.tex",
      "Kết quả năm độ đo (\\%) của hệ thống cơ sở E5+BM25 và cấu hình đề xuất trên toàn bộ truy vấn đã lấy mẫu "
      "(đây không phải tập test độc lập).",
      "tab:proposed", "llccccc",
      "\\textbf{Bộ dữ liệu} & \\textbf{Hệ thống} & \\textbf{P@1} & \\textbf{R@10} & \\textbf{MRR@10} & \\textbf{nDCG@10} & \\textbf{R@20}",
      rows, "\\scriptsize")
check["wins"] = {m: sum(check["proposed"][d]["full"][m] > check["proposed"][d]["base"][m] + 1e-9 for d in DS) for m in METRICS}
check["ties"] = {m: sum(abs(check["proposed"][d]["full"][m] - check["proposed"][d]["base"][m]) < 1e-9 for d in DS) for m in METRICS}

# so với hệ thống cơ sở mạnh nhất
rows = []
for d in DS:
    allp1 = {c: get("orig", d, c) for (cm, dd, c) in list(index) if cm == "orig" and dd == d and c.startswith("p1-")}
    best = max(allp1, key=allp1.get)
    full = get("orig", d, FULL)
    check.setdefault("best_base", {})[d] = dict(cfg=best, v=allp1[best], full=full, n=len(allp1))
    pr = bold_best([allp1[best], full])
    rows.append(f"{d} & \\texttt{{{best}}} & {len(allp1)} & {pr[0]} & {pr[1]} & {fmt(full-allp1[best], True)} \\\\")
table("tab_bestbase.tex",
      "MRR@10 (\\%) của cấu hình đề xuất so với hệ thống cơ sở cao nhất trên từng bộ dữ liệu. "
      "Hệ thống cơ sở được chọn sau khi xem điểm đánh giá, nên phép so sánh nghiêng về phía cơ sở.",
      "tab:bestbase", "llcccc",
      "\\textbf{Bộ dữ liệu} & \\textbf{Cơ sở cao nhất} & \\textbf{Số cơ sở} & \\textbf{Cơ sở} & \\textbf{Đề xuất} & $\\Delta$", rows)

# ---------------------------------------------------------------- ablation
abl = [("$-Q$", combo(q="original")), ("$-R$", combo(reps=("extraction", "anchors"))),
       ("$-E$", combo(reps=("raw", "anchors"))), ("$-A$", combo(reps=("raw", "extraction"))),
       ("$-$BM25", combo(lex="dense")),
       ("$-$E5", combo(["openai", "aiteamvn", "jina"])), ("$-$OpenAI", combo(["e5", "aiteamvn", "jina"])),
       ("$-$AITVN", combo(["e5", "openai", "jina"])), ("$-$Jina", combo(["e5", "openai", "aiteamvn"]))]
rows = []
for d in DS:
    full = get("orig", d, FULL)
    delta = [get("orig", d, c) - full for _, c in abl]
    check.setdefault("ablation", {})[d] = delta
    rows.append(f"{d} & {full:.2f} & " + " & ".join(fmt(x, True) for x in delta) + " \\\\")
counts = [(sum(round(check['ablation'][d][i], 2) < 0 for d in DS),
           sum(round(check['ablation'][d][i], 2) > 0 for d in DS)) for i in range(len(abl))]
check["ablation_down_up"] = dict(zip([n for n, _ in abl], counts))
rows.append("\\hline")
rows.append("Số bộ giảm / tăng & & " + " & ".join(f"{a}/{b}" for a, b in counts) + " \\\\")
table("tab_ablation.tex",
      "Thí nghiệm loại bỏ thành phần. Cột ``Đề xuất'' là MRR@10 (\\%) của cấu hình đề xuất; các cột còn lại là mức thay đổi "
      "(điểm phần trăm) khi bỏ một thành phần. Giá trị âm nghĩa là thành phần đó đang đóng góp tích cực.",
      "tab:ablation", "lc|ccccc|cccc",
      "\\textbf{Bộ dữ liệu} & \\textbf{Đề xuất} & " + " & ".join("\\textbf{%s}" % n for n, _ in abl), rows)

# ---------------------------------------------------------------- ba seed
ms = {(x["dataset"], x["method"], x["metric"]): (float(x["mean"]) * 100, float(x["sample_std"]) * 100)
      for x in csv.DictReader(open(os.path.join(K, "ba-seed", "test_mean_std.csv")))}
rows, rows2 = [], []
for d in DS:
    cells = []
    best = max(ms[(d, m, "MRR@10")][0] for m in ["baseline", "proposed", "dev-selected"])
    for m in ["baseline", "proposed", "dev-selected"]:
        a, s = ms[(d, m, "MRR@10")]
        t = f"{a:.2f} $\\pm$ {s:.2f}"
        cells.append("\\textbf{%s}" % t if f"{a:.2f}" == f"{best:.2f}" else t)
    rows.append(d + " & " + " & ".join(cells) + " \\\\")
    for m, tag, first in [("baseline", "B", "\\multirow{2}{*}{%s}" % d), ("proposed", "P", "")]:
        c2 = [f"{ms[(d, m, metric)][0]:.2f} $\\pm$ {ms[(d, m, metric)][1]:.2f}"
              for metric in ["Precision@1", "Recall@10", "nDCG@10", "Recall@20"]]
        rows2.append(f"{first} & {tag} & " + " & ".join(c2) + " \\\\" + (" \\hline" if tag == "P" and d != DS[-1] else ""))
    check.setdefault("seeds", {})[d] = {m: ms[(d, m, "MRR@10")] for m in ["baseline", "proposed", "dev-selected"]}
table("tab_seeds.tex",
      "MRR@10 (\\%) trên phần test của ba lần chia nhóm (seed 42, 43, 44), trung bình $\\pm$ độ lệch chuẩn mẫu.",
      "tab:seeds", "lccc",
      "\\textbf{Bộ dữ liệu} & \\textbf{E5+BM25} & \\textbf{Đề xuất} & \\textbf{Chọn biểu diễn trên dev}", rows)
table("tab_seeds_other.tex",
      "Bốn độ đo còn lại (\\%) trên phần test của ba lần chia nhóm. B: E5+BM25; P: đề xuất.",
      "tab:seedsother", "lc|cccc",
      "\\textbf{Bộ dữ liệu} & & \\textbf{P@1} & \\textbf{R@10} & \\textbf{nDCG@10} & \\textbf{R@20}", rows2, "\\scriptsize")

by = list(csv.DictReader(open(os.path.join(K, "ba-seed", "by_seed.csv"))))
rows = []
for d in DS:
    cells = []
    for m in ["baseline", "proposed", "alternative"]:
        v = [float(x["value"]) * 100 for x in by if x["dataset"] == d and x["method"] == m and x["split"] == "dev" and x["metric"] == "MRR@10"]
        assert len(v) == 3
        a = sum(v) / 3
        s = (sum((y - a) ** 2 for y in v) / 2) ** 0.5
        cells.append(f"{a:.2f} $\\pm$ {s:.2f}")
    rows.append(d + " & " + " & ".join(cells) + " \\\\")
table("tab_seeds_dev.tex",
      "MRR@10 (\\%) trên phần dev của ba lần chia (seed 42, 43, 44), trung bình $\\pm$ độ lệch chuẩn mẫu; dùng để chọn giữa $R{+}E{+}A$ và $E{+}A$. Hai phương án đều dùng truy vấn viết lại, bốn bộ mã hóa và BM25.",
      "tab:seedsdev", "lccc",
      "\\textbf{Bộ dữ liệu} & \\textbf{E5+BM25} & $R{+}E{+}A$ & $E{+}A$", rows)
dev = {(x["dataset"], x["seed"], x["method"]): float(x["value"]) for x in by if x["split"] == "dev" and x["metric"] == "MRR@10"}
sel = collections.Counter()
for d in DS:
    for s in ["42", "43", "44"]:
        sel["REA" if dev[(d, s, "proposed")] >= dev[(d, s, "alternative")] else "EA"] += 1
check["dev_selection"] = sel
check["seed_wins"] = sum(check["seeds"][d]["proposed"][0] > check["seeds"][d]["baseline"][0] for d in DS)
n = {}
for x in by:
    if x["metric"] == "MRR@10":
        n[(x["dataset"], x["seed"], x["split"])] = int(x["n_queries"])
check["split_sizes"] = {d: {s: (n[(d, s, "dev")], n[(d, s, "test")]) for s in ["42", "43", "44"]} for d in DS}

# ---------------------------------------------------------------- xếp hạng lại
bysrc = {x["source"]: rid for rid, x in audit.items()}
pick = {
    "ALQAC": "docker/ALQAC/full-solution-q1000/runs/all-models-multi-bm25-hybrid-reformulated",
    "CSConDa": "docker/csconda/full-solution-transformed-v1/runs/all-models-multi-bm25-hybrid-reformulated",
    "EduCoQA": "docker/EduCoQA/full-methods-batch/runs/all-models-multi-hybrid-reformulated",
    "VlogQA": "docker/VlogQA/transformed-retrieval-q1000/runs/all-models-multi-hybrid-reformulated",
    "ViRe4MRC": "docker/vire4mrc/full-solution-q1000/runs/all-models-multi-hybrid-reformulated",
    "ViRHE4QA": "docker/ViRHE4QA/full-solution/runs/all-models-multi-bm25-hybrid-reformulated",
    "ZaloLegalQA": "docker/ZaloLegalQA/full-methods-q1000/runs/all-models-multi-hybrid-reformulated",
    "ViNewsQA": "docker/ViNewsQA/transformed-retrieval-q1000-seed42/runs/all-models-multi-bm25-hybrid-reformulated",
    "ViMedAQA": "docker/vimedaqa/full-reformulated/runs/all-models-multi-bm25-hybrid-reformulated",
    "ViHERMES": "docker/vihermes/full-transformed-q1000/runs/all-models-multi-bm25-hybrid-reformulated",
}
rows = []
for d, s in pick.items():
    pre = bysrc["eval/outputs/" + s]
    post = bysrc["eval/outputs/" + s + "/rerank/rerank-v4.0-pro-top50"]
    a, b = metrics(pre), metrics(post)
    used[pre] = f"rerank-pre / {d}"
    used[post] = f"rerank-post / {d}"
    e = runs[pre]["hyperparams"]["extra"]
    reps = sorted({json.dumps(x.get("representation_weights"), sort_keys=True) for x in (e.get("dense_branches") or [])})
    t = runs[post]["time"]["infer_ms_per_sample"]
    nq = list(runs[post]["data"]["n_samples"].values())[0]
    check.setdefault("rerank", {})[d] = dict(n=nq, pre=a, post=b, ms=t, reps=reps,
                                             llm_pre=runs[pre]["llm"], llm_post=runs[post]["llm"],
                                             retr=e.get("retrieval"))
    dsha = (e.get("dataset_identity") or {}).get("corpus_sha256")
    ndoc = next(v["n_documents"] for sp in stats[d].values() for k_, v in sp.items() if k_.split("|")[0] == dsha)
    check["rerank"][d]["n_docs"] = ndoc
    cells = []
    for m in ["Precision@1", "MRR@10", "Recall@10", "nDCG@10", "Recall@20"]:
        cells += bold_best([a[m], b[m]])
    rows.append(f"{d} & {nq} & {ndoc} & " + " & ".join(cells) + f" & {fmt(b['MRR@10']-a['MRR@10'], True)} & {('%.0f' % t) if t else '--'} \\\\")
table("tab_rerank.tex",
      "Ảnh hưởng của xếp hạng lại bằng Cohere \\texttt{rerank-v4.0-pro} trên 50 ứng viên đầu (đợt thực nghiệm tháng 9/2026; "
      "tập truy vấn và biểu diễn khác với các bảng trước). $N$: số truy vấn; ``Kho'': số tài liệu; ``Tr.'': trước, ``S.'': sau xếp hạng lại; $\\Delta$: thay đổi MRR@10; "
      "ms: thời gian ghi trong run cho mỗi truy vấn.",
      "tab:rerank", "lrr|cc|cc|cc|cc|cc|cr",
      " & & & \\multicolumn{2}{c|}{\\textbf{P@1}} & \\multicolumn{2}{c|}{\\textbf{MRR@10}} & \\multicolumn{2}{c|}{\\textbf{R@10}} & \\multicolumn{2}{c|}{\\textbf{nDCG@10}} & \\multicolumn{2}{c|}{\\textbf{R@20}} & & \\\\\n"
      "\\textbf{Bộ dữ liệu} & $N$ & Kho & Tr. & S. & Tr. & S. & Tr. & S. & Tr. & S. & Tr. & S. & $\\Delta$ & ms", rows, "\\scriptsize")
# top-50 so với top-100 trên EduCoQA, và nhánh dense trên ZaloLegalQA
extra = {}
for name, s, top in [("edu100", pick["EduCoQA"], "top100"),
                     ("zalo_dense", "docker/ZaloLegalQA/full-methods-q1000/runs/all-models-multi-dense-reformulated", "top50")]:
    pre = bysrc["eval/outputs/" + s]
    post = bysrc[f"eval/outputs/{s}/rerank/rerank-v4.0-pro-{top}"]
    extra[name] = dict(pre=metrics(pre)["MRR@10"], post=metrics(post)["MRR@10"], ms=runs[post]["time"]["infer_ms_per_sample"])
check["rerank_extra"] = extra

# ---------------------------------------------------------------- truy vấn không dấu
cols = [("orig", BASE), ("unacc", BASE), ("unacc", "p2-bm25-reformulated"),
        ("unacc", "p2-e5-raw-reformulated-bm25"), ("unacc", FULL), ("orig", FULL)]
rows = []
for d in DS:
    vals = [get(c, d, cfg) for c, cfg in cols]
    check.setdefault("robust", {})[d] = vals
    re_ = get("unacc", d, combo(["e5"], ("raw", "extraction"), "original"))
    check.setdefault("robust_re", {})[d] = re_
    mid = bold_best([vals[1], re_] + vals[2:5])
    rows.append(f"{d} & {fmt(vals[0])} & " + " & ".join(mid) + f" & {fmt(vals[5])} \\\\")
table("tab_unaccented.tex",
      "MRR@10 (\\%) khi truy vấn bị bỏ dấu tiếng Việt, kho tài liệu giữ nguyên. $R{+}E$: E5+BM25 giữ thêm đoạn trích. In đậm: cao nhất trong năm cột truy vấn không dấu.",
      "tab:unaccented", "l|c|ccccc|c",
      " & \\textbf{Có dấu} & \\multicolumn{5}{c|}{\\textbf{Truy vấn không dấu}} & \\textbf{Có dấu} \\\\\n"
      "\\textbf{Bộ dữ liệu} & \\textbf{E5+BM25} & \\textbf{E5+BM25} & \\textbf{$R{+}E$} & \\textbf{BM25+$Q$} & \\textbf{E5+BM25+$Q$} & \\textbf{Đề xuất} & \\textbf{Đề xuất}", rows)

res3 = ["CSConDa", "EduCoQA", "VlogQA"]
rows = []
for d in res3:
    v = [get(c, d, cfg) for cfg in [BASE, FULL] for c in ["orig", "unacc", "restored"]]
    check.setdefault("restored", {})[d] = v
    rows.append(d + " & " + " & ".join(fmt(x) for x in v) + " \\\\")
table("tab_restored.tex",
      "MRR@10 (\\%) với ba dạng truy vấn: gốc, bỏ dấu, và đã khôi phục dấu tự động, trên ba bộ dữ liệu có đủ cấu hình.",
      "tab:restored", "l|ccc|ccc",
      " & \\multicolumn{3}{c|}{\\textbf{E5+BM25}} & \\multicolumn{3}{c}{\\textbf{Đề xuất}} \\\\\n"
      "\\textbf{Bộ dữ liệu} & Gốc & Bỏ dấu & Khôi phục & Gốc & Bỏ dấu & Khôi phục", rows)

c = lambda i: " ".join(f"({d},{check['robust'][d][i]:.2f})" for d in DS)
write("fig_unaccented.tex", r"""\begin{figure}[htbp]
\centering
\begin{tikzpicture}
\begin{axis}[ybar, width=0.98\textwidth, height=7.5cm, ymin=0, ymax=100, bar width=4.5pt,
  symbolic x coords={%s}, xtick=data, x tick label style={rotate=40, anchor=east, font=\footnotesize},
  ylabel={MRR@10 (\%%)}, tick label style={font=\footnotesize}, enlarge x limits=0.06,
  legend style={at={(0.5,1.03)}, anchor=south, legend columns=3, font=\footnotesize, /tikz/every even column/.append style={column sep=8pt}}]
\addplot coordinates {%s};
\addplot coordinates {%s};
\addplot coordinates {%s};
\legend{E5+BM25 (có dấu), E5+BM25 (không dấu), Đề xuất (không dấu)}
\end{axis}
\end{tikzpicture}
\caption[Suy giảm MRR@10 khi truy vấn mất dấu và mức phục hồi của cấu hình đề xuất]{Suy giảm MRR@10 khi truy vấn mất dấu và mức phục hồi của cấu hình đề xuất.}
\label{fig:unaccented}
\end{figure}
""" % (",".join(DS), c(0), c(1), c(4)))


# ---------------------------------------------------------------- kích thước tệp nguồn và ví dụ truy vấn
native = json.load(open(os.path.join(K, "data_stats.json")))["native_source_statistics"]


def tex(t):
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
                 ("_", r"\_"), ("{", r"\{"), ("}", r"\}")]:
        t = t.replace(a, b)
    return t


rows, rows2 = [], []
for d in DS:
    v = native[d]["splits"]
    n = sum(x["n_samples"] for x in v.values())
    split = ", ".join(f"{k} {x['n_samples']}" for k, x in v.items()) if len(v) > 1 else "không ghi"
    w = sum(x["context_row_length"]["mean"] * x["n_samples"] for x in v.values()) / n
    mx = max(x["context_row_length"]["max"] for x in v.values())
    check.setdefault("native", {})[d] = dict(n=n, split=split, ctx_mean=w, ctx_max=mx)
    rows.append(f"{d} & {n} & {split} & {w:.1f} & {mx} & {check['data'][d]['nq']} \\\\")
    P = preds(index[("orig", d, BASE)])
    for i, p in P.items():
        q = p["input"].strip()
        if 6 <= len(q.split()) <= 16 and not any(ch.isdigit() or ch in "@/" for ch in q):
            rows2.append(f"{d} & \\textit{{{tex(q)}}} \\\\")
            check.setdefault("qexample", {})[d] = [i, q]
            break
table("tab_native.tex",
      "Tệp nguồn của mười bộ dữ liệu trước khi lấy mẫu. ``Ctx'' là độ dài ngữ cảnh trên từng dòng nguồn (đơn vị khoảng trắng).",
      "tab:native", "lrlrrr",
      "\\textbf{Bộ dữ liệu} & \\textbf{Số dòng nguồn} & \\textbf{Nhãn chia} & \\textbf{Ctx TB} & \\textbf{Ctx max} & \\textbf{Truy vấn lấy mẫu}", rows)
table("tab_qexamples.tex",
      "Ví dụ truy vấn của từng bộ dữ liệu (truy vấn đầu tiên trong tệp kết quả có từ 6 đến 16 đơn vị và không chứa chữ số).",
      "tab:qexamples", "lp{11cm}", "\\textbf{Bộ dữ liệu} & \\textbf{Truy vấn}", rows2)

# ---------------------------------------------------------------- cấu hình cao nhất (khám phá)
rows = []
for d in DS:
    cands = {c: get("orig", d, c) for (cm, dd, c) in list(index) if cm == "orig" and dd == d and c[:3] in ("p2-", "p3-")}
    best = max(sorted(cands), key=cands.get)
    check.setdefault("best_any", {})[d] = dict(cfg=best, v=cands[best], n=len(cands),
                                              all={m: get("orig", d, best, m) for m in METRICS})
    parts = best.split("-")[1:]
    enc = [{"e5": "E5", "openai": "OA", "aiteamvn": "AT", "jina": "J"}[x] for x in parts[:-2] if x in ("e5", "openai", "aiteamvn", "jina")]
    rep_ = [{"raw": "R", "extraction": "E", "anchors": "A"}[x] for x in parts[:-2] if x in ("raw", "extraction", "anchors")]
    assert len(enc) + len(rep_) == len(parts) - 2 and len(cands) == 413, best
    qk = {"original": "gốc", "reformulated": "viết lại"}[parts[-2]]
    bm = {"bm25": "có", "dense": "không"}[parts[-1]]
    rows.append(f"{d} & {', '.join(enc)} & ${'{+}'.join(rep_)}$ & {qk} & {bm} & " +
                " & ".join(fmt(get("orig", d, best, m)) for m in METRICS) + " \\\\")
table("tab_best_any.tex",
      "Khám phá: cấu hình có MRR@10 cao nhất trong các cấu hình đơn lẻ và tổ hợp của từng bộ dữ liệu (\\%). "
      "Việc chọn dùng chính điểm đánh giá nên các số này lạc quan và không phải kết quả cuối. Mỗi bộ chọn trong 413 cấu hình; "
      "khi bằng điểm, lấy tên đứng trước theo thứ tự chữ cái. OA: OpenAI; AT: AITeamVN; J: Jina.",
      "tab:bestany", "llllcccccc",
      "\\textbf{Bộ dữ liệu} & \\textbf{Bộ mã hóa} & \\textbf{Biểu diễn} & \\textbf{Truy vấn} & \\textbf{BM25} & "
      "\\textbf{P@1} & \\textbf{R@10} & \\textbf{MRR@10} & \\textbf{nDCG@10} & \\textbf{R@20}",
      rows, "\\scriptsize")

# ---------------------------------------------------------------- mức khôi phục dấu của truy vấn
import difflib
import re


def toks(t):
    return re.findall(r"\w+", unicodedata.normalize("NFC", t).casefold())


def recovery(orig, other):
    hit = tot = exact = 0
    for i in orig:
        a, b = toks(orig[i]["input"]), toks(other[i]["input"])
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        hit += sum(m.size for m in sm.get_matching_blocks())
        tot += len(a)
        exact += a == b
    return 100 * hit / tot, 100 * exact / len(orig)


rows = []
for d in DS:
    O = preds(index[("orig", d, BASE)])
    cells = []
    for c, cfg in [("unacc", BASE), ("unacc", "p2-bm25-reformulated"), ("restored", BASE)]:
        rid = index.get((c, d, cfg))
        if rid is None:
            cells.append(None)
            continue
        X = preds(rid)
        assert X.keys() == O.keys(), (c, d, "id khác nhau")
        cells.append(recovery(O, X))
    check.setdefault("recovery", {})[d] = cells
    rows.append(d + " & " + " & ".join(f"{x[0]:.1f} & {x[1]:.1f}" if x else "-- & --" for x in cells) + " \\\\")
table("tab_recovery.tex",
      "Mức khớp với truy vấn gốc có dấu của truy vấn bỏ dấu, truy vấn bỏ dấu sau khi viết lại bằng Qwen và truy vấn khôi phục dấu "
      "tự động. ``ĐV'': tỷ lệ (\\%) đơn vị của truy vấn gốc khớp theo dãy; ``TV'': tỷ lệ (\\%) truy vấn trùng khớp "
      "toàn dãy sau chuẩn hóa và tách đơn vị theo mục~\\ref{sec:unaccent}.",
      "tab:recovery", "l|cc|cc|cc",
      " & \\multicolumn{2}{c|}{\\textbf{Bỏ dấu}} & \\multicolumn{2}{c|}{\\textbf{Bỏ dấu rồi viết lại}} & \\multicolumn{2}{c}{\\textbf{Khôi phục tự động}} \\\\\n"
      "\\textbf{Bộ dữ liệu} & ĐV & TV & ĐV & TV & ĐV & TV", rows)


# ---------------------------------------------------------------- phân tích lỗi
def rank(p):
    gold = set(p["gold"])
    for i, x in enumerate(p["pred"], 1):
        if x in gold:
            return i
    return None


def bucket(r):
    if r == 1:
        return 0
    if r is not None and r <= 10:
        return 1
    if r is not None and r <= 100:
        return 2
    return 3


rr = lambda r: 1 / r if r and r <= 10 else 0.0
rows, rows2 = [], []
tot = collections.Counter()
for d in DS:
    A, B = preds(index[("orig", d, BASE)]), preds(index[("orig", d, FULL)])
    assert A.keys() == B.keys()
    ra = {i: rank(A[i]) for i in A}
    rb = {i: rank(B[i]) for i in B}
    for rk, cfg in [(ra, BASE), (rb, FULL)]:
        mrr = 100 * sum(rr(x) for x in rk.values()) / len(rk)
        assert abs(mrr - get("orig", d, cfg)) < 1e-6, (d, cfg, mrr)
    N = len(A)
    ha = collections.Counter(bucket(x) for x in ra.values())
    hb = collections.Counter(bucket(x) for x in rb.values())
    up = sum(rr(rb[i]) > rr(ra[i]) for i in A)
    down = sum(rr(rb[i]) < rr(ra[i]) for i in A)
    rec = sum(bucket(ra[i]) >= 2 and bucket(rb[i]) <= 1 for i in A)
    lost = sum(bucket(ra[i]) <= 1 and bucket(rb[i]) >= 2 for i in A)
    miss = [i for i in A if bucket(rb[i]) >= 2]
    shortm = sum(len(A[i]["input"].split()) <= 5 for i in miss)
    check.setdefault("errors", {})[d] = dict(N=N, base=[ha[k] for k in range(4)], full=[hb[k] for k in range(4)],
                                             up=up, down=down, rec=rec, lost=lost, miss=len(miss), shortmiss=shortm)
    tot.update(N=N, up=up, down=down, rec=rec, lost=lost, bm2=ha[2], bm3=ha[3], fm2=hb[2], fm3=hb[3])
    pct = lambda h: " & ".join(f"{100*h[k]/N:.1f}" for k in range(4))
    rows.append(f"{d} & {pct(ha)} & {pct(hb)} \\\\")
    rows2.append(f"{d} & {N} & {up} & {down} & {N-up-down} & {rec} & {lost} \\\\")
check["errors_total"] = tot
table("tab_errors.tex",
      "Phân bố vị trí của tài liệu liên quan đầu tiên (\\% truy vấn). H1: hạng 1; H2--10; H11--100; ``Mất'': ngoài 100 ứng viên.",
      "tab:errors", "l|cccc|cccc",
      " & \\multicolumn{4}{c|}{\\textbf{E5+BM25}} & \\multicolumn{4}{c}{\\textbf{Đề xuất}} \\\\\n"
      "\\textbf{Bộ dữ liệu} & H1 & H2--10 & H11--100 & Mất & H1 & H2--10 & H11--100 & Mất", rows)
rows2.append("\\hline")
rows2.append(f"\\textbf{{Tổng}} & {tot['N']} & {tot['up']} & {tot['down']} & {tot['N']-tot['up']-tot['down']} & {tot['rec']} & {tot['lost']} \\\\")
table("tab_transitions.tex",
      "So sánh theo từng truy vấn giữa cấu hình đề xuất và E5+BM25. ``Tăng/Giảm'': RR@10 tăng hoặc giảm; "
      "``Cứu được'': tài liệu liên quan từ ngoài top 10 vào top 10; ``Đánh mất'': chiều ngược lại.",
      "tab:transitions", "lrrrrrr",
      "\\textbf{Bộ dữ liệu} & $N$ & \\textbf{Tăng} & \\textbf{Giảm} & \\textbf{Giữ nguyên} & \\textbf{Cứu được} & \\textbf{Đánh mất}", rows2)

# ---------------------------------------------------------------- tỷ lệ thất bại theo đặc trưng truy vấn
DEMO = {"này", "đó", "kia", "vậy", "ấy", "nó"}


def fail_rate(ids, A):
    return 100 * sum((rank(A[i]) or 999) > 10 for i in ids) / len(ids)


rows = []
for d in DS:
    A, B = preds(index[("orig", d, BASE)]), preds(index[("orig", d, FULL)])
    cells = []
    for f in [lambda q: len(q.split()) <= 5, lambda q: bool(DEMO & set(toks(q)))]:
        yes = [i for i in A if f(A[i]["input"])]
        no = [i for i in A if not f(A[i]["input"])]
        if len(yes) < 30:
            cells += [str(len(yes)), "--", "--"]
            check.setdefault("failrate", {}).setdefault(d, []).append((len(yes), None, None))
        else:
            a, b = fail_rate(yes, B), fail_rate(no, B)
            cells += [str(len(yes)), f"{a:.1f}", f"{b:.1f}"]
            check.setdefault("failrate", {}).setdefault(d, []).append((len(yes), a, b))
    rows.append(f"{d} & {fail_rate(list(A), B):.1f} & " + " & ".join(cells) + " \\\\")
table("tab_failrate.tex",
      "Tỷ lệ truy vấn (\\%) của cấu hình đề xuất không có tài liệu liên quan trong top 10, tách theo truy vấn ngắn ($\\le 5$ đơn vị) "
      "và truy vấn chứa từ chỉ định (này, đó, kia, vậy, ấy, nó; không gồm ``thế''). Nhóm dưới 30 truy vấn không tính.",
      "tab:failrate", "lc|ccc|ccc",
      " & & \\multicolumn{3}{c|}{\\textbf{Truy vấn ngắn}} & \\multicolumn{3}{c}{\\textbf{Có từ chỉ định}} \\\\\n"
      "\\textbf{Bộ dữ liệu} & \\textbf{Chung} & $n$ & Có & Không & $n$ & Có & Không", rows)

# ---------------------------------------------------------------- thời gian xử lý (bản thảo bài báo của nhóm, Bảng 4)
TIME = {  # giây/truy vấn: Ref, +Q, E, A, R+E, M, Cố định
    "CSConDa": [.186, 45.160, .196, .201, .276, 7.301, 52.810],
    "EduCoQA": [.151, 38.925, .154, .156, .170, 6.690, 45.563],
    "VlogQA": [.147, 33.391, .160, .243, .242, 6.784, 40.686],
    "ViRe4MRC": [.131, 33.513, .142, .220, .218, 6.776, 40.747],
    "ViRHE4QA": [.138, 42.785, .141, .144, .160, 6.715, 49.538],
    "ALQAC": [.158, 52.305, .161, .161, .181, 6.771, 59.070],
    "ZaloLegalQA": [.155, 44.488, .175, .245, .247, 6.993, 51.852],
    "ViNewsQA": [.146, 39.622, .194, .190, .259, 6.886, 47.165],
    "ViMedAQA": [.150, 43.690, .160, .238, .237, 6.898, 51.022],
    "UIT-ViQuAD": [.160, 42.475, .174, .179, .252, 6.835, 49.774],
}
rows = [d + " & " + " & ".join(f"{x:.3f}" for x in TIME[d]) + " \\\\" for d in DS]
table("tab_time.tex",
      "Thời gian ước tính cho mỗi truy vấn (giây) trên CPU, ghép từ thời gian mã hóa và tìm kiếm đo cục bộ, một lượt gọi API OpenAI (4.985 s) "
      "và thời gian viết lại trung bình đã ghi của Qwen. Nguồn: bản thảo bài báo của nhóm.",
      "tab:time", "lccccccc",
      "\\textbf{Bộ dữ liệu} & \\textbf{E5+BM25} & $+Q$ & $E$ & $A$ & $R{+}E$ & $M$ & \\textbf{Đề xuất}", rows)

NAMES = ["Ref", "Q", "E", "A", "R+E", "M", "ĐX"]
NEO = {"Ref": "west", "Q": "south", "E": "south", "A": "north", "R+E": "west", "M": "south", "ĐX": "south"}
NEO_RIENG = {("CSConDa", "E"): "north", ("CSConDa", "A"): "west", ("VlogQA", "Q"): "north", ("VlogQA", "R+E"): "south west",
             ("ViNewsQA", "Q"): "north"}
plots = []
for k, d in enumerate(["CSConDa", "VlogQA", "ViNewsQA"]):
    delta = [0.0] + check["interventions"][d][1:]
    nodes = "\n".join("\\node[font=\\scriptsize, anchor=%s, inner sep=3pt] at (axis cs:%s,%.2f) {%s};"
                      % (NEO_RIENG.get((d, n), NEO[n]), t, v, n.replace("R+E", "$R{+}E$")) for t, v, n in zip(TIME[d], delta, NAMES))
    pts = " ".join(f"({t},{v:.2f})" for t, v in zip(TIME[d], delta))
    plots.append("\\begin{semilogxaxis}[at={(%.2f\\textwidth,0)}, title={%s}%s]\n\\addplot[only marks, mark=*, mark size=1.6pt, blue!70!black] "
                 "coordinates {%s};\n%s\n\\end{semilogxaxis}"
                 % (0.31 * k, d, ", ylabel={$\\Delta$ MRR@10 (điểm phần trăm)}" if k == 0 else ", yticklabels={}", pts, nodes))
write("fig_tradeoff.tex", r"""\begin{figure}[htbp]
\centering
\begin{tikzpicture}
\pgfplotsset{every axis/.append style={width=0.375\textwidth, height=7.2cm, xmin=0.07, xmax=300, ymin=-5.5, ymax=10,
  xtick={0.1,1,10,100}, xlabel={Giây (thang log)}, tick label style={font=\footnotesize}, label style={font=\footnotesize},
  title style={font=\footnotesize\bfseries}, ymajorgrids}}
%s
\end{tikzpicture}
\caption[Đánh đổi giữa mức thay đổi MRR@10 và thời gian ước tính mỗi truy vấn]{Đánh đổi giữa mức thay đổi MRR@10 so với E5+BM25 và thời gian ước tính mỗi truy vấn trên ba bộ dữ liệu. Ref: E5+BM25; ĐX: cấu hình đề xuất.}
\label{fig:tradeoff}
\end{figure}
""" % "\n".join(plots))

# ví dụ viết lại truy vấn (E5+BM25, chỉ đổi truy vấn)
examples = []
for d in ["CSConDa", "VlogQA", "ViRe4MRC", "ViRHE4QA"]:
    A, B = preds(index[("orig", d, BASE)]), preds(index[("orig", d, "p2-e5-raw-reformulated-bm25")])
    for i in A:
        a, b = rr(rank(A[i])), rr(rank(B[i]))
        if abs(a - b) >= 0.9 and len(A[i]["input"].split()) <= 14 and A[i]["input"] != B[i]["input"]:
            examples.append((d, i, A[i]["input"], B[i]["input"], a, b))
with open(os.path.join(OUT, "examples.tsv"), "w", encoding="utf-8") as f:
    for e in examples:
        f.write("\t".join(map(str, e)) + "\n")

with open(os.path.join(OUT, "check.json"), "w", encoding="utf-8") as f:
    json.dump(check, f, ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "used_runs.tsv"), "w", encoding="utf-8") as f:
    for rid, why in used.items():
        f.write(f"{why}\t{rid}\n")
print("OK", len(used), "runs;", len(examples), "ví dụ")
