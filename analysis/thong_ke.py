"""Hàm dùng chung: gom cụm truy vấn, bootstrap theo cụm, hiệu chỉnh Holm và ghi bảng LaTeX."""
import collections
import os
import random
import re
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Tables")
os.makedirs(OUT, exist_ok=True)
DS = ["CSConDa", "EduCoQA", "VlogQA", "ViRe4MRC", "ViRHE4QA",
      "ALQAC", "ZaloLegalQA", "ViNewsQA", "ViMedAQA", "UIT-ViQuAD"]
B = 10000


def chuan(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def nhom(P):
    """Thành phần liên thông theo tài liệu đúng chung hoặc truy vấn trùng sau chuẩn hóa."""
    cha = {i: i for i in P}

    def goc(i):
        while cha[i] != i:
            cha[i] = cha[cha[i]]
            i = cha[i]
        return i
    thay = {}
    for i, p in P.items():
        for k in p["gold"] + [("q", chuan(p["input"]))]:
            cha[goc(i)] = goc(thay.setdefault(k, i))
    g = collections.defaultdict(list)
    for i in P:
        g[goc(i)].append(i)
    return list(g.values())


def bootstrap(delta, groups, seed=42):
    g = [(sum(delta[i] for i in x), len(x)) for x in groups]
    th = sum(a for a, _ in g) / len(delta)
    rnd = random.Random(seed)
    s = []
    for _ in range(B):
        m = rnd.choices(g, k=len(g))
        s.append(sum(a for a, _ in m) / sum(n for _, n in m))
    u = sum(abs(x - th) >= abs(th) - 1e-14 for x in s)
    s.sort()
    q = lambda p: s[min(B - 1, int(round(p * (B - 1))))]
    return 100 * th, 100 * q(.025), 100 * q(.975), (1 + u) / (1 + B)


def holm(ps):
    o = sorted(range(len(ps)), key=ps.__getitem__)
    out, cur = [0] * len(ps), 0
    for k, i in enumerate(o):
        cur = max(cur, min(1, (len(ps) - k) * ps[i]))
        out[i] = cur
    return out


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


def write(name, cap, lab, spec, head, rows):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write("%% Tệp sinh tự động bởi scripts/gen_extra.py -- không sửa tay.\n"
                "\\begin{table}[t]\n\\centering\n\\caption%s{%s}\n\\label{%s}\n\\footnotesize\n"
                "\\setlength{\\tabcolsep}{4pt}\n\\begin{adjustbox}{max width=\\textwidth}\n\\begin{tabular}{%s}\n"
                "\\hline\n%s \\\\\n\\hline\n%s\n\\hline\n\\end{tabular}\n\\end{adjustbox}\n\\end{table}\n"
                % (ngan(cap, lab), cap, lab, spec, head, tru("\n".join(rows))))
