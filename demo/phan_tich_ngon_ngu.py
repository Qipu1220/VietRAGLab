"""Ước lượng tỷ lệ bản ghi đoạn trích viết bằng tiếng Anh, theo hai dấu hiệu trên bề mặt.

- khong_dau_viet: không chứa ký tự riêng của tiếng Việt (bỏ sót câu tiếng Anh có tên riêng tiếng Việt);
- hu_tu_anh: có từ ba lượt hư từ tiếng Anh trở lên.

Chạy: uv run python phan_tich_ngon_ngu.py     Đầu ra: ket_qua_ngon_ngu.json
"""
import json
import os
import re
import unicodedata

import loi

VIET = re.compile(r"[ăâđêôơưàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ]")
ANH = re.compile(r"\b(the|and|of|is|are|was|were|with|for|that|to|in|by|from|has|have|it)\b")
ra = {}
for bo in loi.TEP:
    with open(os.path.join(loi.CACHE, "doan_trich", bo + ".json"), encoding="utf-8") as f:
        vb = [t for _, t in json.load(f)]
    khong = [t for t in vb if not VIET.search(unicodedata.normalize("NFC", t).lower())]
    ra[bo] = {"ban_ghi": len(vb), "khong_dau_viet": len(khong), "ty_le": 100 * len(khong) / len(vb), "vi_du": khong[:3]}
    anh = [t for t in vb if len(ANH.findall(t.lower())) >= 3]
    ra[bo].update(hu_tu_anh=len(anh), ty_le_anh=100 * len(anh) / len(vb), vi_du_anh=anh[:3])
    print(bo, len(khong), len(vb), round(ra[bo]["ty_le"], 1), len(anh), round(ra[bo]["ty_le_anh"], 1), [t[:90] for t in anh[-2:]])
print(sum(v["khong_dau_viet"] for v in ra.values()), sum(v["hu_tu_anh"] for v in ra.values()), sum(v["ban_ghi"] for v in ra.values()))
with open(os.path.join(loi.HERE, "ket_qua_ngon_ngu.json"), "w", encoding="utf-8") as f:
    json.dump(ra, f, ensure_ascii=False, indent=1)
