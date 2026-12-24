"""Sinh bảng chi phí ngoại tuyến (Tables/tab_offline.tex) từ scripts/data/."""
import csv
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "Tables"
OUT.mkdir(exist_ok=True)
ORDER = ["CSConDa", "EduCoQA", "VlogQA", "ViRe4MRC", "ViRHE4QA", "ALQAC",
         "ZaloLegalQA", "ViNewsQA", "ViMedAQA", "UIT-ViQuAD"]
HEAD = "% Tệp sinh tự động bởi scripts/gen_offline.py -- không sửa tay.\n"


def rows(name):
    with open(HERE / "data" / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def table(name, caption, label, spec, header, body):
    text = (HEAD + "\\begin{table}[t]\n\\centering\n"
            f"\\caption[Quy mô biểu diễn sinh thêm và dung lượng chỉ mục]{{{caption}}}\n\\label{{{label}}}\n"
            "\\footnotesize\n\\setlength{\\tabcolsep}{4pt}\n"
            "\\begin{adjustbox}{max width=\\textwidth}\n"
            f"\\begin{{tabular}}{{{spec}}}\n\\hline\n{header}\\\\\n\\hline\n"
            + "".join(line + "\\\\\n" for line in body)
            + "\\hline\n\\end{tabular}\n\\end{adjustbox}\n\\end{table}\n")
    (OUT / name).write_text(text, encoding="utf-8")


size = defaultdict(int)
recs = {}
for r in rows("index_sizes.csv"):
    size[r["dataset"], r["rep"]] += int(r["bytes"])
    if r["model"] == "e5":
        recs[r["dataset"], r["rep"]] = int(r["records"])
stats = {r["dataset"]: r for r in rows("transform_stats.csv")}

body, ratios = [], []
for d in ORDER:
    s = stats[d]
    raw = size[d, "raw"] / 1e6
    gen = (size[d, "extraction"] + size[d, "anchors"]) / 1e6
    ratios.append((raw + gen) / raw)
    assert recs[d, "raw"] == int(s["parents"]), d
    assert recs[d, "anchors"] == int(s["anchors"]), d
    body.append(f"{d} & {s['parents']} & {s['units']} & {recs[d, 'extraction']} & "
                f"{s['anchors']} & {raw:.1f} & {gen:.1f} & {(raw + gen) / raw:.1f}")
table("tab_offline.tex",
      "Quy mô biểu diễn sinh thêm và dung lượng chỉ mục (tổng của bốn bộ mã hóa, "
      "MB $=10^6$ byte). ``Đơn vị'': đoạn trích do mô hình sinh; ``Bản ghi'': "
      "bản ghi sau khi tách theo giới hạn token.",
      "tab:offline", "lr|rrr|rrr",
      "\\textbf{Bộ dữ liệu} & \\textbf{Tài liệu} & \\textbf{Đơn vị $E$} & "
      "\\textbf{Bản ghi $E$} & \\textbf{Câu neo $A$} & \\textbf{MB $R$} & "
      "\\textbf{MB $E{+}A$} & \\textbf{Tỷ lệ $\\frac{R{+}E{+}A}{R}$}", body)

print("ratio", min(ratios), max(ratios))
